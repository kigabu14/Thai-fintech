import streamlit as st
import yfinance as yf
import pandas as pd
from tqdm import tqdm
from ta.momentum import RSIIndicator
from ta.trend import MACD
from ta.volatility import BollingerBands
import io
from datetime import datetime, timedelta
import time
import requests
from bs4 import BeautifulSoup
import json
import numpy as np
from scipy import stats
import os
import feedparser
import newspaper
from newspaper import Article
import plotly.graph_objects as go
from plotly.subplots import make_subplots
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="Universal Trading Strategy Backtester",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize tutorial state
if 'tutorial_completed' not in st.session_state:
    st.session_state.tutorial_completed = False
if 'tutorial_step' not in st.session_state:
    st.session_state.tutorial_step = 0
if 'show_tutorial' not in st.session_state:
    st.session_state.show_tutorial = False

def show_tutorial_overlay():
    """Display interactive tutorial overlay"""
    tutorial_steps = [
        {
            "title": "🎯 ยินดีต้อนรับสู่ระบบ Backtest กลยุทธ์การเทรด!",
            "content": """
            **เครื่องมือนี้จะช่วยคุณ:**
            - ทดสอบกลยุทธ์การเทรด 8 แบบขั้นสูง
            - วิเคราะห์หุ้นไทย, ทอง-Forex, หุ้นสหรัฐ
            - ดูความแม่นยำและกำไรที่เป็นไปได้
            - รับสัญญาณการซื้อขายแบบเรียลไทม์
            
            **คลิก "ถัดไป" เพื่อเริ่มทัวร์!**
            """,
            "highlight": None
        },
        {
            "title": "📊 เลือกตลาดการเทรด",
            "content": """
            **ขั้นตอนที่ 1: เลือกตลาด**
            
            มี 4 ตลาดให้เลือก:
            - **Thai SET 100 (Auto)**: หุ้นไทย TOP 100 (ปล่อยว่างจะเลือกอัตโนมัติ)
            - **Gold & Forex**: ทอง, เงิน, สกุลเงินหลัก
            - **US Stocks**: หุ้นสหรัฐ (Tech Giants, S&P 500, Dow Jones)
            - **Custom Input**: ใส่รหัสหุ้นเอง
            
            **แนะนำเริ่มต้น:** Thai SET 100 (Auto)
            """,
            "highlight": "market_selection"
        },
        {
            "title": "⏰ เลือก Timeframe และช่วงเวลา",
            "content": """
            **ขั้นตอนที่ 2: ตั้งค่าเวลา**
            
            **Timeframe (ความถี่ข้อมูล):**
            - **5m, 15m, 30m**: สำหรับ Scalping/Day Trading
            - **1h, 4h**: สำหรับ Swing Trading
            - **1d**: สำหรับ Position Trading
            
            **ช่วงเวลา:**
            - **1mo-3mo**: ทดสอบระยะสั้น
            - **6mo-1y**: ทดสอบระยะกลาง
            - **2y-3y**: ทดสอบระยะยาว
            
            **แนะนำเริ่มต้น:** 1d timeframe, 6mo period
            """,
            "highlight": "timeframe_selection"
        },
        {
            "title": "🎯 ตั้งค่า Risk Management",
            "content": """
            **ขั้นตอนที่ 3: จัดการความเสี่ยง**
            
            **Take Profit (%):** เป้าหมายกำไร
            - มือใหม่: 3-5%
            - มีประสบการณ์: 5-10%
            
            **Stop Loss (%):** จำกัดความสูญเสีย
            - แนะนำ: 2-3%
            - อัตราส่วน Risk:Reward ที่ดี = 1:2
            
            **Win Rate Threshold:** เลือกเฉพาะหุ้นที่มีความแม่นยำสูง
            - เริ่มต้น: 60-70%
            - ระดับสูง: 80%+
            """,
            "highlight": "risk_management"
        },
        {
            "title": "🚀 เริ่มการวิเคราะห์",
            "content": """
            **ขั้นตอนที่ 4: รันการวิเคราะห์**
            
            1. คลิกปุ่ม **"🚀 Start Backtesting"**
            2. รอระบบประมวลผล (1-3 นาที)
            3. ดูผลลัพธ์ที่แสดงขึ้น
            
            **สิ่งที่จะได้:**
            - ตารางผลลัพธ์ทุกหุ้น
            - สัญญาณการซื้อขายวันนี้
            - การวิเคราะห์ขั้นสูง
            - รายงาน Telegram (ถ้าตั้งค่า)
            """,
            "highlight": "start_button"
        },
        {
            "title": "📈 เข้าใจผลลัพธ์",
            "content": """
            **ขั้นตอนที่ 5: อ่านผลลัพธ์**
            
            **คอลัมน์สำคัญ:**
            - **WinRate(%)**: ความแม่นยำของหุ้น
            - **Avg_Max_Gain(%)**: กำไรสูงสุดเฉลี่ย
            - **Best_Strategy**: กลยุทธ์ที่ดีที่สุดสำหรับหุ้นนั้น
            - **Hold_Recommendation**: คำแนะนำการถือ
            
            **สัญญาณวันนี้:**
            - ราคาแนะนำเข้า
            - เป้า Take Profit/Stop Loss
            - ข้อมูล Technical Analysis
            """,
            "highlight": "results_section"
        },
        {
            "title": "🎓 เคล็ดลับสำหรับมือใหม่",
            "content": """
            **💡 เคล็ดลับสำคัญ:**
            
            1. **เริ่มด้วยเงินน้อย:** ใช้เงินที่เสียแล้วไม่กระทบชีวิต
            2. **ศึกษากลยุทธ์:** อ่านคำอธิบายแต่ละกลยุทธ์ด้านล่าง
            3. **ทดสอบย้อนหลัง:** ดู Backtest ก่อนลงทุนจริง
            4. **จัดการเงิน:** ไม่เกิน 2-3% ของเงินทุนต่อคำสั่ง
            5. **ตั้ง Stop Loss:** ทุกครั้งไม่มีข้อยกเว้น
            
            **พร้อมเริ่มต้นแล้ว!** 🚀
            """,
            "highlight": None
        }
    ]
    
    if st.session_state.tutorial_step < len(tutorial_steps):
        step = tutorial_steps[st.session_state.tutorial_step]
        
        # Create tutorial modal
        with st.container():
            content_html = step['content'].replace('\n', '<br>')
            modal_html = f"""
                <div style="
                    position: fixed;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    background-color: rgba(0, 0, 0, 0.7);
                    z-index: 9999;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                ">
                    <div style="
                        background: white;
                        padding: 30px;
                        border-radius: 15px;
                        max-width: 600px;
                        max-height: 80vh;
                        overflow-y: auto;
                        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                    ">
                        <h2 style="color: #1f4e79; margin-top: 0;">{step['title']}</h2>
                        <div style="color: #333; line-height: 1.6;">
                            {content_html}
                        </div>
                    </div>
                </div>
            """
            st.markdown(modal_html, unsafe_allow_html=True)
            
            # Tutorial navigation
            col1, col2, col3 = st.columns([1, 2, 1])
            
            with col1:
                if st.session_state.tutorial_step > 0:
                    if st.button("⬅️ ก่อนหน้า", key=f"prev_{st.session_state.tutorial_step}"):
                        st.session_state.tutorial_step -= 1
                        st.rerun()
            
            with col2:
                st.markdown(f"<div style='text-align: center; color: #666;'>ขั้นตอน {st.session_state.tutorial_step + 1} จาก {len(tutorial_steps)}</div>", unsafe_allow_html=True)
            
            with col3:
                if st.session_state.tutorial_step < len(tutorial_steps) - 1:
                    if st.button("ถัดไป ➡️", key=f"next_{st.session_state.tutorial_step}"):
                        st.session_state.tutorial_step += 1
                        st.rerun()
                else:
                    if st.button("🎯 เริ่มใช้งาน", key="finish_tutorial"):
                        st.session_state.tutorial_completed = True
                        st.session_state.show_tutorial = False
                        st.success("🎉 ทัวร์เสร็จสิ้น! พร้อมเริ่มการวิเคราะห์")
                        st.rerun()
            
            # Skip tutorial option
            st.markdown("<hr>", unsafe_allow_html=True)
            if st.button("❌ ข้ามทัวร์", key="skip_tutorial"):
                st.session_state.tutorial_completed = True
                st.session_state.show_tutorial = False
                st.rerun()

def show_welcome_screen():
    """Show welcome screen for first-time users"""
    if not st.session_state.tutorial_completed and not st.session_state.show_tutorial:
        st.markdown("""
        <div style="
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 40px;
            border-radius: 15px;
            text-align: center;
            color: white;
            margin: 20px 0;
        ">
            <h1 style="margin-bottom: 20px;">🎯 ยินดีต้อนรับสู่ระบบ Trading Strategy Backtester</h1>
            <p style="font-size: 18px; margin-bottom: 30px;">
                เครื่องมือวิเคราะห์และทดสอบกลยุทธ์การเทรดแบบมืออาชีพ<br>
                รองรับหุ้นไทย, ทอง-Forex, และหุ้นสหรัฐ
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            st.markdown("### 🚀 เริ่มต้นใช้งาน")
            
            col_tutorial, col_skip = st.columns(2)
            
            with col_tutorial:
                if st.button("📚 เริ่มทัวร์การใช้งาน", key="start_tutorial", help="แนะนำสำหรับผู้ใช้ใหม่"):
                    st.session_state.show_tutorial = True
                    st.session_state.tutorial_step = 0
                    st.rerun()
            
            with col_skip:
                if st.button("⚡ ข้ามไปใช้งานเลย", key="skip_to_main", help="สำหรับผู้ที่มีประสบการณ์"):
                    st.session_state.tutorial_completed = True
                    st.rerun()
        
        # Feature highlights
        st.markdown("### ✨ ฟีเจอร์หลัก")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown("""
            **🎯 8 กลยุทธ์ขั้นสูง**
            - Multi-Oscillator Reversal
            - MACD + Multi-Momentum
            - Bollinger Bands + Channel
            - Multi-Timeframe Momentum
            - Advanced Mean Reversion
            - Multi-Confirmation Breakout
            - Institutional Money Flow
            - Volatility Expansion
            """)
        
        with col2:
            st.markdown("""
            **📊 3 ตลาดหลัก**
            - หุ้นไทย SET 100
            - ทอง & Forex (21 คู่)
            - หุ้นสหรัฐ (Tech, S&P, Dow)
            """)
        
        with col3:
            st.markdown("""
            **⚡ การวิเคราะห์แบบเรียลไทม์**
            - ข้อมูล 5m ถึง 1d
            - 15+ ตัวบ่งชี้ทางเทคนิค
            - การคำนวณต้นทุนจริง
            """)
        
        with col4:
            st.markdown("""
            **🤖 ฟีเจอร์พิเศษ**
            - วิเคราะห์ข่าวด้วย AI
            - รายงาน Telegram
            - ตรวจจับการปั่นหุ้น
            - คำแนะนำการลงทุน
            """)
        
        return True
    return False

# Show welcome screen for first-time users
if show_welcome_screen():
    st.stop()

# Show tutorial overlay if active
if st.session_state.show_tutorial:
    show_tutorial_overlay()
    st.stop()

# Title and description
st.title("📈 Universal Trading Strategy Backtester")
st.markdown("### 🎯 วิเคราะห์กลยุทธ์การเทรดแบบครบวงจร")

# Usage Instructions
with st.expander("📚 คู่มือการใช้งาน", expanded=False):
    st.markdown("""
    ## 🎯 วิธีการใช้งาน
    
    ### 1. เลือกตลาด
    - **หุ้นไทย (SET 100)**: เว้นว่างช่อง ticker = วิเคราะห์ SET 100 ทั้งหมด
    - **Gold & Forex**: เลือกทองคำ และสกุลเงินหลัก 21 รายการ
    - **หุ้นสหรัฐ**: รวมกลุม Tech Giants, S&P 500, Dow Jones
    - **Custom**: ป้อน ticker เอง เช่น AAPL, TSLA, PTT.BK
    
    ### 2. ตั้งค่าการวิเคราะห์
    - **Timeframe**: 5m, 15m, 30m, 1h, 4h, 1d (สำหรับความถี่สัญญาณ)
    - **Period**: 1mo-3y (ข้อมูลย้อนหลังสำหรับ backtest)
    - **Take Profit/Stop Loss**: เป้าหมายกำไรและขาดทุนสูงสุด (%)
    - **Min Win Rate**: กรองเฉพาะหุ้นที่มีอัตราชนะสูงกว่าที่กำหนด
    
    ### 3. เริ่มการวิเคราะห์
    - กดปุ่ม **"🚀 Run Backtest Analysis"**
    - รอผลลัพธ์ประมาณ 1-3 นาที (ขึ้นกับจำนวนหุ้น)
    
    ### 4. อ่านผลลัพธ์
    - **ตารางหลัก**: รายชื่อหุ้นทั้งหมดและสถิติ
    - **หุ้นที่ควรเฝ้าดู**: กรองตาม Win Rate ที่ตั้งไว้
    - **การวิเคราะห์ขั้นสูง**: แนวโน้ม, ปันผล, ความเสี่ยงการปั่น
    - **สัญญาณซื้อวันนี้**: รายการหุ้นที่มีสัญญาณในวันปัจจุบัน
    
    ### 5. ส่งผลลัพธ์เข้า Telegram
    - กดปุ่ม **"📱 ส่ง Telegram"** ในส่วนผลลัพธ์
    - ระบบจะส่งรายงานสรุป + ไฟล์ CSV อัตโนมัติ
    """)
    
    st.markdown("---")
    
    st.markdown("""
    ## 📊 คำอธิบายข้อมูลแต่ละคอลัมน์
    
    ### ข้อมูลราคาและเทคนิคัล
    - **เปิด/ปิด**: ราคาเปิด/ปิดล่าสุด
    - **EMA9/EMA21**: Moving Average แบบ Exponential 9 และ 21 วัน
    - **RSI**: Relative Strength Index (0-100) - วัดความแรง/อ่อนของราคา
    
    ### สถิติการ Backtest
    - **Win Rate (%)**: อัตราการชนะจากการทดสอบย้อนหลัง
    - **ศักยภาพสูงสุด (%)**: กำไรสูงสุดที่เป็นไปได้เฉลี่ย
    - **ประสิทธิภาพ (%)**: ผลตอบแทนจริงหลังหักค่าใช้จ่าย
    - **คะแนนโอกาส**: คะแนนรวมจาก Win Rate และศักยภาพ
    
    ### แนวรับ-แนวต้าน
    - **แนวรับ/แนวต้าน**: ระดับราคาที่หุ้นมักกลับตัว
    - **ระยะแนวรับ/ต้าน (%)**: ระยะห่างจากราคาปัจจุบัน
    
    ### การจัดการความเสี่ยง
    - **ราคาเข้าแนะนำ**: ราคาที่แนะนำให้เข้าซื้อ
    - **เป้าหมาย TP**: ราคาเป้าหมายขาย (Take Profit)
    - **ตัดขาดทุน**: ราคา Stop Loss
    - **R:R**: อัตราส่วน Risk:Reward
    
    ### การวิเคราะห์ขั้นสูง
    - **เทรนด์สั้น/ยาว**: แนวโน้มราคาระยะสั้น (5-20 วัน) และยาว (50-200 วัน)
    - **คำแนะนำการถือ**: ถือยาว+เทรดสั้น, เทรดสั้นเท่านั้น, หลีกเลี่ยง
    - **สัญญาณปริมาณ**: การวิเคราะห์ปริมาณการซื้อขาย
    - **คะแนนสะสม**: การสะสม/กระจายหุ้น (-100 ถึง 100)
    
    ### การวิเคราะห์ปันผล 💰
    - **ผลตอบแทนปันผล (%)**: อัตราปันผลต่อปี
    - **ปันผลครั้งล่าสุด**: จำนวนเงินปันผลต่อหุ้นครั้งล่าสุด (บาท/หุ้น)
    - **ผลกระทบปันผล (%)**: ผลกระทบต่อราคาหลังจ่ายปันผล
    - **จำนวนครั้งจ่าย**: จำนวนครั้งที่จ่ายปันผลใน 12 เดือน
    
    ### ความเสี่ยงการปั่น ⚠️
    - **ระดับเสี่ยง**: ต่ำ, ปานกลาง, สูง
    - **คะแนนปั่น**: คะแนนความเสี่ยง 0-100
    - **ปริมาณพุ่ง**: จำนวนครั้งที่ปริมาณผิดปกติ
    - **ราคากลับตัว**: จำนวนครั้งที่ราคากลับตัวรวดเร็ว
    
    ### การวิเคราะห์ข่าวและผลกระทบ 📰
    - **คะแนนข่าว**: คะแนนรวมจากข่าวล่าสุด (-10 ถึง +10)
    - **ข่าวบวก/ลบ**: จำนวนข่าวที่มีผลกระทบบวก/ลบ
    - **ข่าวสำคัญ**: สรุปข่าวที่มีผลกระทบสูงที่สุด
    - **แนวโน้มข่าว**: แนวโน้มของข่าวใน 7 วันที่ผ่านมา
    
    ## 🚀 กลยุทธ์การเทรด 8 แบบ (รวมกลยุทธ์ใหม่!)
    
    ### กลยุทธ์ที่ 1-6: ปรับปรุงแล้ว! (Enhanced)
    - **Multi-Oscillator Reversal**: RSI + Stochastic + Williams %R + การยืนยันด้วยปริมาณ
    - **MACD + Multi-Momentum**: MACD + MFI + CCI + ROC + Trend Strength
    - **Bollinger Bands + Channel**: BB + Price Channel + VWMA + ATR
    - **Multi-Timeframe Momentum**: EMA Alignment + โมเมนตัม + ปริมาณ
    - **Advanced Mean Reversion**: หลายตัวบ่งชี้ oversold + BB + MFI + CCI
    - **Multi-Confirmation Breakout**: ทะลุแนวต้าน + RSI + Stochastic + EMAs
    
    ### กลยุทธ์ใหม่! 🆕
    
    **🏦 กลยุทธ์ที่ 7: Institutional Money Flow**
    - **หลักการ**: ตรวจจับการสะสมหุ้นของสถาบันและนักลงทุนรายใหญ่
    - **สัญญาณ**: Volume Price Trend + MFI สูง + ราคาเหนือ VWMA + ROC บวก + EMA เรียงตัว
    - **เหมาะกับ**: ผู้ที่ต้องการตามรอยเงินสถาบัน และลงทุนระยะกลาง-ยาว
    - **ข้อดี**: มักได้หุ้นที่มีกองทุนสนใจ, ความเสี่ยงต่ำกว่า
    - **ข้อควรระวัง**: สัญญาณอาจช้ากว่า, ต้องใช้ทุนมากกว่า
    
    **💨 กลยุทธ์ที่ 8: Volatility Expansion**
    - **หลักการ**: จับจังหวะก่อนการระเบิดของความผันผวน (volatility breakout)
    - **สัญญาณ**: BB Squeeze + ความผันผวนต่ำ + ปริมาณเพิ่ม + ราคาเริ่มเคลื่อนไหว
    - **เหมาะกับ**: ผู้ที่ชอบความเสี่ยงสูง ผลตอบแทนสูง
    - **ข้อดี**: ศักยภาพกำไรสูงมากเมื่อถูก, เหมาะสำหรับ scalping/day trading
    - **ข้อควรระวัง**: ความเสี่ยงสูง, ต้องตัดขาดทุนเร็ว
    
    ### การเลือกใช้กลยุทธ์ตามบุคลิก
    - **มือใหม่**: เริ่มจาก Strategy 1, 5 (Mean Reversion)
    - **ชอบความปลอดภัย**: Strategy 7 (Institutional Money Flow)
    - **ตามเทรนด์**: Strategy 2, 4 (Momentum)
    - **ชอบเสี่ยง**: Strategy 6, 8 (Breakout, Volatility)
    - **มืออาชีพ**: ใช้หลายกลยุทธ์ร่วมกัน
    """)

# OpenAI Setup Instructions
with st.expander("🔑 วิธีตั้งค่า OpenAI API Key", expanded=False):
    st.markdown("""
    ## 🔑 การตั้งค่า OpenAI API Key
    
    ### 1. สมัครและรับ API Key
    - ไปที่ [platform.openai.com](https://platform.openai.com)
    - สมัครสมาชิกหรือเข้าสู่ระบบ
    - ไปที่ "API Keys" ในเมนู
    - คลิก "+ Create new secret key"
    - ตั้งชื่อและคัดลอก API Key (ขึ้นต้นด้วย sk-...)
    
    ### 2. เพิ่ม API Key ใน Replit
    - ที่แถบด้านซ้ายของ Replit คลิค "Secrets" (🔒)
    - คลิก "+ New Secret"
    - ใส่ key: `OPENAI_API_KEY`
    - ใส่ value: API Key ที่ได้จาก OpenAI
    - คลิก "Add Secret"
    
    ### 3. เริ่มต้นใช้งาน
    - Restart แอป (กดปุ่ม Run ใหม่)
    - ฟีเจอร์วิเคราะห์ข่าวจะเปิดใช้งานอัตโนมัติ
    
    ### 4. ค่าใช้จ่าย (ประมาณ)
    - GPT-4o: ~$0.005 ต่อข่าว (ประมาณ 0.2 บาท)
    - วิเคราะห์ 100 ข่าว ≈ $0.50 (ประมาณ 20 บาท)
    - แนะนำเติมเครดิต $5-10 เพื่อเริ่มต้น
    
    ### 5. ทางเลือกฟรี
    - สามารถใช้การวิเคราะห์แบบฟรีได้โดยไม่ต้องตั้งค่า API Key
    - การวิเคราะห์แบบฟรีใช้คำศัพท์พื้นฐานในการประเมิน
    - เหมาะสำหรับการใช้งานเบื้องต้น
    """)
    
    # Check API Key Status
    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        st.success("✅ OpenAI API Key ถูกตั้งค่าแล้ว - ฟีเจอร์วิเคราะห์ข่าวพร้อมใช้งาน")
    else:
        st.warning("⚠️ ยังไม่ได้ตั้งค่า OpenAI API Key - ฟีเจอร์วิเคราะห์ข่าวจะไม่ทำงาน")

st.markdown("---")

# Sidebar configuration
st.sidebar.header("⚙️ Configuration")

# Tutorial restart button for returning users
if st.session_state.tutorial_completed:
    st.sidebar.markdown("---")
    if st.sidebar.button("📚 เริ่มทัวร์อีกครั้ง", help="ดูคำแนะนำการใช้งานอีกครั้ง"):
        st.session_state.show_tutorial = True
        st.session_state.tutorial_step = 0
        st.rerun()

# Data source selection
data_source = st.sidebar.selectbox(
    "🔌 Data Source",
    ["Yahoo Finance", "SET Direct (Beta)"],
    index=0,
    help="Choose data source: Yahoo Finance (stable) or SET Direct (experimental)"
)

# Thai SET 100 stocks
DEFAULT_TICKERS = [
    # SET 50 Core
    "PTT.BK", "KBANK.BK", "SCB.BK", "AOT.BK", "ADVANC.BK", "CPALL.BK", "BBL.BK", "GULF.BK",
    "SCC.BK", "TOP.BK", "PTTEP.BK", "CPN.BK", "BDMS.BK", "KTB.BK", "RATCH.BK", "EGCO.BK",
    "IVL.BK", "TU.BK", "TTB.BK", "TISCO.BK", "BEM.BK", "AWC.BK", "TRUE.BK", "LH.BK",
    "BJC.BK", "MINT.BK", "GLOBAL.BK", "HMPRO.BK", "CRC.BK", "BH.BK", "EA.BK", "SAWAD.BK",
    "KCE.BK", "PLANB.BK", "OSP.BK", "WHA.BK", "JMART.BK", "DELTA.BK", "CBG.BK", "GPSC.BK",

    # SET 51-100 (เฉพาะที่ทำงาน)
    "BTS.BK", "CENTEL.BK", "BANPU.BK", "BGRIM.BK", "IRPC.BK", "DOHOME.BK",
    "ORI.BK", "QH.BK", "AMATA.BK", "BA.BK", "CK.BK", "ERW.BK", "PSL.BK",
    "SPRC.BK", "TCAP.BK", "WHAUP.BK", "CHG.BK", "SIRI.BK", "BCPG.BK",
    "RS.BK", "TKN.BK", "BEAUTY.BK", "DUSIT.BK", "CPF.BK", "VGI.BK", "SINGER.BK",
    "MAJOR.BK", "THANI.BK", "BEC.BK", "TPIPL.BK", "FN.BK", "ITD.BK", "MONO.BK",
    "COM7.BK", "GUNKUL.BK", "NOBLE.BK", "KLINIQ.BK", "SUPER.BK", "STA.BK", "PRIN.BK",
    "MTC.BK", "FORTH.BK", "TEAM.BK", "COCOCO.BK", "TSE.BK", "AAV.BK",
    "UV.BK", "TCC.BK", "MGT.BK", "THREL.BK", "BE8.BK", "ANAN.BK", "BCP.BK"
]

# Trading Mode Selection  
trading_mode = st.sidebar.selectbox(
    "🎯 Trading Mode",
    ["Standard (คุณภาพสูง)", "Aggressive (Trade เยอะ)", "Conservative (ปลอดภัย)"],
    index=0,
    help="เลือกโหมดการเทรด: Standard=คุณภาพดี, Aggressive=Trade เยอะขึ้น, Conservative=ปลอดภัย"
)

# Display trading mode explanation
if trading_mode == "Aggressive (Trade เยอะ)":
    st.sidebar.info("🔥 โหมด Aggressive: เงื่อนไขหลวม = Trade เยอะขึ้น แต่ความแม่นยำอาจลดลง")
elif trading_mode == "Conservative (ปลอดภัย)":
    st.sidebar.info("🛡️ โหมด Conservative: เงื่อนไขเข้มงวด = Trade น้อย แต่ความแม่นยำสูงขึ้น")
else:
    st.sidebar.info("⚖️ โหมด Standard: สมดุลระหว่างจำนวน Trade และความแม่นยำ")

# Market selection
market_type = st.sidebar.selectbox(
    "🏪 Market Type",
    ["Thai SET 100 (Auto)", "Custom Input", "Gold & Forex", "US Stocks"],
    index=0,
    help="เลือกประเภทตลาดที่ต้องการวิเคราะห์"
)

# Forex and Gold symbols (tested working symbols)
FOREX_GOLD_SYMBOLS = {
    "GC=F": "ทอง (Gold Futures)",
    "GLD": "ทอง ETF (SPDR Gold)",
    "IAU": "ทอง ETF (iShares Gold)",
    "SGOL": "ทอง ETF (Aberdeen Gold)",
    "AAAU": "ทอง ETF (Goldman Sachs Gold)",
    "PHYS": "ทอง ETF (Sprott Physical Gold)",
    "SI=F": "เงิน (Silver Futures)",
    "SLV": "เงิน ETF (Silver ETF)",
    "EURUSD=X": "EUR/USD",
    "GBPUSD=X": "GBP/USD",
    "USDJPY=X": "USD/JPY",
    "AUDUSD=X": "AUD/USD",
    "USDCHF=X": "USD/CHF",
    "USDCAD=X": "USD/CAD",
    "NZDUSD=X": "NZD/USD",
    "EURJPY=X": "EUR/JPY",
    "GBPJPY=X": "GBP/JPY",
    "AUDJPY=X": "AUD/JPY",
    "EURGBP=X": "EUR/GBP",
    "EURAUD=X": "EUR/AUD",
    "GBPAUD=X": "GBP/AUD"
}

# User inputs based on market type
if market_type == "Thai SET 100 (Auto)":
    tickers_input = ""  # Empty for auto SET 100
    st.sidebar.info("📊 จะใช้หุ้น SET 100 ทั้งหมด (~100 ตัว)")
elif market_type == "Gold & Forex":
    selected_forex = st.sidebar.multiselect(
        "💰 Select Gold & Forex Pairs",
        options=list(FOREX_GOLD_SYMBOLS.keys()),
        default=["GLD", "EURUSD=X", "GBPUSD=X"],
        format_func=lambda x: FOREX_GOLD_SYMBOLS[x]
    )
    tickers_input = ", ".join(selected_forex) if selected_forex else "GLD"
    st.sidebar.info(f"📊 เลือกแล้ว: {len(selected_forex)} คู่เงิน/ทองคำ")
    st.sidebar.markdown("""
    💡 **ทองคำ:** 
    - **GLD, IAU**: ทอง ETF ง่ายที่สุด
    - **GC=F**: ทอง Futures (ผันผวนสูง)
    - **PHYS**: ทองคำจริง (Physical Gold)
    """)
elif market_type == "US Stocks":
    us_stocks_preset = st.sidebar.selectbox(
        "🇺🇸 US Stock Presets",
        ["Custom", "Tech Giants", "S&P 500 Top 10", "Dow Jones"],
        index=0
    )
    
    if us_stocks_preset == "Tech Giants":
        tickers_input = "AAPL, GOOGL, MSFT, AMZN, TSLA, META, NFLX, NVDA"
    elif us_stocks_preset == "S&P 500 Top 10":
        tickers_input = "AAPL, MSFT, GOOGL, AMZN, TSLA, BRK-B, UNH, JNJ, JPM, V"
    elif us_stocks_preset == "Dow Jones":
        tickers_input = "AAPL, MSFT, UNH, GS, HD, MCD, V, CRM, CAT, AXP"
    else:
        tickers_input = st.sidebar.text_area(
            "📊 US Stock Tickers",
            value="AAPL, GOOGL, TSLA",
            height=100,
            help="ตัวอย่าง: AAPL, GOOGL, TSLA, MSFT"
        )
else:  # Custom Input
    tickers_input = st.sidebar.text_area(
        "📊 Stock Tickers (ว่างเปล่า = SET 100 อัตโนมัติ)",
        value="",  # Empty by default for auto SET 100
        height=200,
        help="ปล่อยว่างเปล่า = ใช้ SET 100 ทั้งหมด\nหุ้นไทย: PTT.BK, KBANK.BK\nหุ้นอเมริกา: AAPL, GOOGL, TSLA\nForex: XAUUSD=X, EURUSD=X"
    )

timeframe = st.sidebar.selectbox(
    "Timeframe",
    ["1d", "1h", "4h", "5m", "15m", "30m"],
    index=0
)

period = st.sidebar.selectbox(
    "Period",
    ["3mo", "6mo", "1y", "1mo"],
    index=0
)

# Auto-adjust period based on timeframe limitations
if timeframe in ['5m', '15m', '30m']:
    if period in ['6mo', '1y', '2y']:
        st.sidebar.warning(f"⚠️ Timeframe {timeframe} ข้อมูลจำกัดเฉพาะ 60 วัน - ปรับเป็น 2mo อัตโนมัติ")
        period = '2mo'
elif timeframe in ['1h', '4h']:
    if period in ['1y', '2y']:
        st.sidebar.warning(f"⚠️ Timeframe {timeframe} ข้อมูลจำกัด - ปรับเป็น 6mo อัตโนมัติ")
        period = '6mo'

tp_percent = st.sidebar.number_input(
    "Take Profit (%)",
    min_value=0.1,
    max_value=20.0,
    value=3.5,
    step=0.1
)

sl_percent = st.sidebar.number_input(
    "Stop Loss (%)",
    min_value=0.1,
    max_value=10.0,
    value=1.5,
    step=0.1
)

min_winrate = st.sidebar.number_input(
    "Min Win Rate (%)",
    min_value=50.0,
    max_value=95.0,
    value=70.0,
    step=5.0,
    help="Win Rate ขั้นต่ำสำหรับหุ้นที่ควรเฝ้าดู"
)

# Display current settings summary
st.sidebar.markdown("---")
st.sidebar.markdown("**Current Settings:**")
st.sidebar.write(f"• Data Source: {data_source}")
st.sidebar.write(f"• Timeframe: {timeframe}")
st.sidebar.write(f"• Period: {period}")
st.sidebar.write(f"• Take Profit: {tp_percent}%")
st.sidebar.write(f"• Stop Loss: {sl_percent}%")
st.sidebar.write(f"• Min Win Rate: {min_winrate}%")
# Display current selection based on market type
if market_type == "Thai SET 100 (Auto)":
    if tickers_input.strip():
        ticker_list = [t.strip() for t in tickers_input.split('\n') if t.strip()]
        st.sidebar.write(f"• หุ้นที่เลือก: {len(ticker_list)} ตัว")
    else:
        ticker_list = DEFAULT_TICKERS
        st.sidebar.write(f"• หุ้น SET 100: {len(ticker_list)} ตัว (อัตโนมัติ)")
elif market_type == "Gold & Forex":
    if tickers_input.strip():
        ticker_list = [t.strip() for t in tickers_input.split(',') if t.strip()]
        st.sidebar.write(f"• Gold & Forex: {len(ticker_list)} คู่เงิน")
    else:
        ticker_list = list(FOREX_GOLD_SYMBOLS.keys())
        st.sidebar.write(f"• Gold & Forex: {len(ticker_list)} คู่เงิน (อัตโนมัติ)")
elif market_type == "US Stocks":
    if tickers_input.strip():
        ticker_list = [t.strip() for t in tickers_input.split(',') if t.strip()]
        st.sidebar.write(f"• US Stocks: {len(ticker_list)} ตัว")
    else:
        ticker_list = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "META", "NFLX", "NVDA"]
        st.sidebar.write(f"• US Stocks: {len(ticker_list)} ตัว (Tech Giants)")
else:  # Custom Input
    ticker_list = [t.strip() for t in tickers_input.split('\n') if t.strip()]
    st.sidebar.write(f"• Custom: {len(ticker_list)} ตัว")

# Strategy descriptions
with st.expander("📖 กลยุทธ์การเทรด"):
    st.markdown("""
    **กลยุทธ์ที่ 1: RSI กลับตัว + เทรนด์**
    - RSI < 35 (ขายเกิน) และเริ่มขึ้น
    - EMA9 > EMA21 (เทรนด์ขึ้น) + ราคาขึ้น

    **กลยุทธ์ที่ 2: MACD + ปริมาณยืนยัน**
    - MACD ข้ามขึ้นเหนือศูนย์ + เทรนด์สอดคล้อง
    - ปริมาณ > 1.2 เท่าของเฉลี่ย + RSI 40-70

    **กลยุทธ์ที่ 3: Bollinger Bands + Volume Breakout**
    - ราคาอยู่ในช่วง 30% ล่างของ BB แต่เริ่มขึ้น
    - ปริมาณสูง + เหนือ EMA9

    **กลยุทธ์ที่ 4: โมเมนตัม + เทรนด์**
    - ราคาเหนือ EMA9, EMA เรียงตัวขึ้น
    - ราคาขึ้น + โมเมนตัมดี (RSI 45-75)

    **กลยุทธ์ที่ 5: การกลับสู่ค่าเฉลี่ย**
    - RSI < 40 + ใกล้แถบล่างของ BB
    - เหนือจุดต่ำล่าสุด + เทรนด์ระยะยาวขึ้น
    
    **กลยุทธ์ที่ 6: ทะลุแนวต้าน (ใหม่)**
    - ทะลุเหนือแนวต้านด้วยปริมาณ
    - เกณฑ์ปรับตาม timeframe
    """)

# SET Direct Data Fetcher
class SETDataFetcher:
    """Fetch stock data directly from SET website"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def get_stock_data(self, symbol, period_days=180):
        """Fetch historical data for a stock symbol from SET"""
        try:
            # Remove .BK suffix if present
            clean_symbol = symbol.replace('.BK', '')
            
            # For now, fall back to Yahoo Finance with .BK suffix
            # In production, would implement proper SET API integration
            return None
            
        except Exception as e:
            return None

def fetch_stock_data(ticker, period, timeframe, data_source="Yahoo Finance", market_type="Thai SET 100 (Auto)"):
    """Unified function to fetch stock data from different sources"""
    
    # Clean ticker symbol based on market type
    original_ticker = ticker
    
    if market_type == "Thai SET 100 (Auto)" or market_type == "Custom Input":
        # For Thai stocks, ensure .BK suffix
        if data_source == "SET Direct (Beta)":
            # Try SET Direct first
            set_fetcher = SETDataFetcher()
            df = set_fetcher.get_stock_data(ticker, period)
            
            if df is not None:
                return df
            else:
                # Fallback to Yahoo Finance with .BK suffix
                ticker = ticker if '.BK' in ticker else f"{ticker}.BK"
        else:
            # For Yahoo Finance, ensure .BK suffix for Thai stocks
            if not ticker.endswith('.BK') and not any(x in ticker for x in ['=X', '-']):
                ticker = f"{ticker}.BK"
    
    elif market_type == "Gold & Forex":
        # For Forex/Gold, use exact symbol (already has =X suffix)
        ticker = original_ticker
        
    elif market_type == "US Stocks":
        # For US stocks, remove .BK if accidentally added
        ticker = original_ticker.replace('.BK', '')
    
    # Yahoo Finance (default or fallback)
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=timeframe)
        
        # Handle MultiIndex columns if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)
        
        # Add retry logic for failed requests
        if df.empty:
            # Try with shorter period if original fails
            shorter_periods = {'1y': '6mo', '6mo': '3mo', '3mo': '1mo'}
            if period in shorter_periods:
                df = stock.history(period=shorter_periods[period], interval=timeframe)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.droplevel(1)
        
        return df if not df.empty else None
        
    except Exception as e:
        print(f"Error fetching data for {ticker}: {e}")
        return None

def analyze_long_short_trend(df):
    """วิเคราะห์แนวโน้มระยะยาว vs ระยะสั้น"""
    try:
        # คำนวณ Moving Averages หลายระยะ
        df['MA5'] = df['Close'].rolling(5).mean()
        df['MA20'] = df['Close'].rolling(20).mean()
        df['MA50'] = df['Close'].rolling(50).mean()
        df['MA200'] = df['Close'].rolling(200).mean() if len(df) > 200 else df['Close'].rolling(len(df)//2).mean()
        
        current_price = df['Close'].iloc[-1]
        ma5 = df['MA5'].iloc[-1] if not pd.isna(df['MA5'].iloc[-1]) else current_price
        ma20 = df['MA20'].iloc[-1] if not pd.isna(df['MA20'].iloc[-1]) else current_price
        ma50 = df['MA50'].iloc[-1] if not pd.isna(df['MA50'].iloc[-1]) else current_price
        ma200 = df['MA200'].iloc[-1] if not pd.isna(df['MA200'].iloc[-1]) else current_price
        
        # วิเคราะห์แนวโน้ม
        short_trend = "ขาขึ้น" if current_price > ma5 > ma20 else "ขาลง" if current_price < ma5 < ma20 else "ไซด์เวย์"
        long_trend = "ขาขึ้น" if current_price > ma50 > ma200 else "ขาลง" if current_price < ma50 < ma200 else "ไซด์เวย์"
        
        # แนะนำการถือ
        if short_trend == "ขาขึ้น" and long_trend == "ขาขึ้น":
            recommendation = "ถือยาว + เทรดสั้น"
        elif short_trend == "ขาลง" and long_trend == "ขาลง":
            recommendation = "หลีกเลี่ยง"
        elif short_trend == "ขาขึ้น" and long_trend == "ขาลง":
            recommendation = "เทรดสั้นเท่านั้น"
        elif short_trend == "ขาลง" and long_trend == "ขาขึ้น":
            recommendation = "รอจังหวะดิ่งเพื่อถือยาว"
        else:
            recommendation = "รอสัญญาณชัดเจน"
            
        return {
            'short_trend': short_trend,
            'long_trend': long_trend,
            'recommendation': recommendation,
            'price_vs_ma50': round((current_price - ma50) / ma50 * 100, 2),
            'price_vs_ma200': round((current_price - ma200) / ma200 * 100, 2)
        }
    except:
        return {'short_trend': 'ไม่ทราบ', 'long_trend': 'ไม่ทราบ', 'recommendation': 'ข้อมูลไม่เพียงพอ', 'price_vs_ma50': 0, 'price_vs_ma200': 0}

def analyze_volume_patterns(df):
    """วิเคราะห์รูปแบบปริมาณการซื้อขาย"""
    try:
        df['Volume_MA20'] = df['Volume'].rolling(20).mean()
        df['Volume_Ratio'] = df['Volume'] / df['Volume_MA20']
        df['Price_Change'] = df['Close'].pct_change()
        
        recent_volume = df['Volume_Ratio'].tail(5).mean()
        recent_price_change = df['Price_Change'].tail(5).mean()
        
        # ตรวจสอบปริมาณผิดปกติ
        unusual_volume = recent_volume > 2.0
        high_volume_up = (df['Volume_Ratio'].iloc[-1] > 1.5) and (df['Price_Change'].iloc[-1] > 0)
        high_volume_down = (df['Volume_Ratio'].iloc[-1] > 1.5) and (df['Price_Change'].iloc[-1] < 0)
        
        if high_volume_up:
            volume_signal = "ซื้อแรง"
        elif high_volume_down:
            volume_signal = "ขายแรง"
        elif unusual_volume:
            volume_signal = "ปริมาณผิดปกติ"
        else:
            volume_signal = "ปกติ"
            
        return {
            'volume_signal': volume_signal,
            'volume_ratio': round(recent_volume, 2),
            'unusual_volume': unusual_volume,
            'accumulation_score': calculate_accumulation_score(df)
        }
    except:
        return {'volume_signal': 'ไม่ทราบ', 'volume_ratio': 1.0, 'unusual_volume': False, 'accumulation_score': 0}

def calculate_accumulation_score(df):
    """คำนวณคะแนนการสะสม/การกระจาย"""
    try:
        # On Balance Volume (OBV) แบบง่าย
        df['OBV'] = 0
        for i in range(1, len(df)):
            if df['Close'].iloc[i] > df['Close'].iloc[i-1]:
                df['OBV'].iloc[i] = df['OBV'].iloc[i-1] + df['Volume'].iloc[i]
            elif df['Close'].iloc[i] < df['Close'].iloc[i-1]:
                df['OBV'].iloc[i] = df['OBV'].iloc[i-1] - df['Volume'].iloc[i]
            else:
                df['OBV'].iloc[i] = df['OBV'].iloc[i-1]
        
        # เทรนด์ OBV
        obv_trend = np.polyfit(range(len(df.tail(20))), df['OBV'].tail(20), 1)[0]
        
        if obv_trend > 0:
            return min(100, max(0, obv_trend * 1000))  # Scale to 0-100
        else:
            return max(-100, min(0, obv_trend * 1000))
    except:
        return 0

def detect_manipulation(df):
    """ตรวจจับการปั่นราคา"""
    try:
        # คำนวณความผิดปกติ
        df['Price_Volatility'] = df['Close'].rolling(20).std()
        df['Volume_Volatility'] = df['Volume'].rolling(20).std()
        
        # ตัวชี้วัดการปั่น
        recent_volatility = df['Price_Volatility'].tail(5).mean()
        normal_volatility = df['Price_Volatility'].head(-5).mean()
        
        volume_spikes = (df['Volume'] > df['Volume'].rolling(20).mean() * 3).sum()
        price_reversals = 0
        
        # นับการกลับตัวอย่างรวดเร็ว
        for i in range(len(df)-5, len(df)):
            if i > 0:
                change1 = df['Close'].iloc[i] - df['Close'].iloc[i-1]
                if i < len(df)-1:
                    change2 = df['Close'].iloc[i+1] - df['Close'].iloc[i]
                    if (change1 > 0 and change2 < 0) or (change1 < 0 and change2 > 0):
                        if abs(change1) > df['Close'].iloc[i] * 0.02:  # มากกว่า 2%
                            price_reversals += 1
        
        manipulation_score = 0
        if recent_volatility > normal_volatility * 2:
            manipulation_score += 30
        if volume_spikes > 2:
            manipulation_score += 25
        if price_reversals > 2:
            manipulation_score += 45
            
        risk_level = "สูง" if manipulation_score > 70 else "ปานกลาง" if manipulation_score > 40 else "ต่ำ"
        
        return {
            'manipulation_score': manipulation_score,
            'risk_level': risk_level,
            'volume_spikes': volume_spikes,
            'price_reversals': price_reversals
        }
    except:
        return {'manipulation_score': 0, 'risk_level': 'ไม่ทราบ', 'volume_spikes': 0, 'price_reversals': 0}

def analyze_dividend_impact(ticker, df):
    """วิเคราะห์ผลกระทบจากปันผล"""
    try:
        # ดึงข้อมูลปันผล (ง่ายๆ)
        stock = yf.Ticker(ticker)
        dividends = stock.dividends
        
        if dividends.empty:
            return {'has_dividend': False, 'impact_score': 0, 'next_dividend': 'ไม่มี'}
        
        # หาปันผลล่าสุด
        last_dividend_date = dividends.index[-1]
        last_dividend_amount = dividends.iloc[-1]
        
        # คำนวณผลตอบแทนปันผลจากข้อมูลจริง 12 เดือน
        recent_dividends = dividends[dividends.index >= (datetime.now() - pd.DateOffset(months=12))]
        annual_dividend = recent_dividends.sum() if len(recent_dividends) > 0 else last_dividend_amount
        dividend_yield = (annual_dividend / df['Close'].iloc[-1]) * 100
        
        # ตรวจสอบการดิ่งหลังปันผล
        ex_dividend_impact = 0
        dividend_dates = dividends.index[-3:] if len(dividends) >= 3 else dividends.index
        
        for div_date in dividend_dates:
            # หาราคาใกล้วันจ่ายปันผล
            nearby_prices = df[df.index >= div_date - timedelta(days=5)]
            nearby_prices = nearby_prices[nearby_prices.index <= div_date + timedelta(days=5)]
            
            if len(nearby_prices) > 2:
                before_price = nearby_prices['Close'].iloc[0]
                after_price = nearby_prices['Close'].iloc[-1]
                impact = (after_price - before_price) / before_price * 100
                ex_dividend_impact += impact
        
        avg_impact = ex_dividend_impact / len(dividend_dates) if len(dividend_dates) > 0 else 0
        
        return {
            'has_dividend': True,
            'dividend_yield': round(dividend_yield, 2),
            'avg_ex_dividend_impact': round(avg_impact, 2),
            'last_dividend_amount': round(float(last_dividend_amount), 2),
            'dividend_count_12m': len(dividends),
            'total_dividend_12m': round(float(annual_dividend), 2),
            'impact_score': abs(avg_impact)
        }
    except:
        return {'has_dividend': False, 'impact_score': 0, 'dividend_yield': 0, 'avg_ex_dividend_impact': 0, 'last_dividend_amount': 0}

def send_to_telegram(message, file_path=None):
    """ส่งข้อความและไฟล์เข้า Telegram"""
    try:
        TELEGRAM_TOKEN = '7682424925:AAFfhhP6K0Be2DbkbAF4DIRfXdwRr40s8I8'
        TELEGRAM_CHAT_ID = '-4849122265'
        
        import requests
        
        # ส่งข้อความ
        telegram_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        data = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': message,
            'parse_mode': 'HTML'
        }
        response = requests.post(telegram_url, data=data)
        
        # ส่งไฟล์ถ้ามี
        if file_path and os.path.exists(file_path):
            file_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendDocument"
            with open(file_path, 'rb') as file:
                files = {'document': file}
                data = {'chat_id': TELEGRAM_CHAT_ID}
                file_response = requests.post(file_url, data=data, files=files)
                return response.status_code == 200 and file_response.status_code == 200
        
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending to Telegram: {e}")
        return False

def calculate_trend_analysis(df, ticker):
    """วิเคราะห์แนวโน้มของหุ้น"""
    try:
        latest = df.iloc[-1]
        
        # Calculate moving averages if not exists
        if 'MA50' not in df.columns:
            df['MA50'] = df['Close'].rolling(50).mean()
        if 'MA200' not in df.columns:
            df['MA200'] = df['Close'].rolling(200).mean()
        
        current_price = latest['Close']
        ma50 = latest.get('MA50', current_price)
        ma200 = latest.get('MA200', current_price)
        
        # Short-term trend (5-20 days)
        short_trend_pct = (current_price - df['Close'].iloc[-5]) / df['Close'].iloc[-5] * 100 if len(df) >= 5 else 0
        short_trend = "ขึ้น" if short_trend_pct > 2 else "ลง" if short_trend_pct < -2 else "ไซด์เวย์"
        
        # Long-term trend (50-200 days)
        long_trend_pct = (current_price - df['Close'].iloc[-50]) / df['Close'].iloc[-50] * 100 if len(df) >= 50 else 0
        long_trend = "ขึ้น" if long_trend_pct > 5 else "ลง" if long_trend_pct < -5 else "ไซด์เวย์"
        
        # Price vs moving averages
        price_vs_ma50 = (current_price - ma50) / ma50 * 100 if ma50 > 0 else 0
        price_vs_ma200 = (current_price - ma200) / ma200 * 100 if ma200 > 0 else 0
        
        # Recommendation
        if price_vs_ma50 > 5 and price_vs_ma200 > 5:
            recommendation = "ถือยาว+เทรดสั้น"
        elif price_vs_ma50 > 0:
            recommendation = "เทรดสั้นเท่านั้น"
        else:
            recommendation = "หลีกเลี่ยง"
        
        return {
            'short_trend': short_trend,
            'long_trend': long_trend,
            'recommendation': recommendation,
            'price_vs_ma50': price_vs_ma50,
            'price_vs_ma200': price_vs_ma200
        }
    except:
        return {
            'short_trend': 'ไม่ทราบ',
            'long_trend': 'ไม่ทราบ',
            'recommendation': 'หลีกเลี่ยง',
            'price_vs_ma50': 0,
            'price_vs_ma200': 0
        }

def calculate_volume_analysis(df, ticker):
    """วิเคราะห์ปริมาณการซื้อขาย"""
    try:
        latest = df.iloc[-1]
        
        # Volume signals
        avg_volume = df['Volume'].rolling(20).mean().iloc[-1] if len(df) >= 20 else latest['Volume']
        volume_ratio = latest['Volume'] / avg_volume if avg_volume > 0 else 1
        
        if volume_ratio > 2:
            volume_signal = "ปริมาณสูงมาก"
        elif volume_ratio > 1.5:
            volume_signal = "ปริมาณสูง"
        elif volume_ratio < 0.5:
            volume_signal = "ปริมาณต่ำ"
        else:
            volume_signal = "ปริมาณปกติ"
        
        # Accumulation/Distribution Score
        price_change = df['Close'].pct_change()
        volume_weighted_change = (price_change * df['Volume']).rolling(10).sum()
        accumulation_score = volume_weighted_change.iloc[-1] if len(volume_weighted_change) > 0 else 0
        
        return {
            'volume_signal': volume_signal,
            'volume_ratio': volume_ratio,
            'accumulation_score': accumulation_score
        }
    except:
        return {
            'volume_signal': 'ไม่ทราบ',
            'volume_ratio': 1.0,
            'accumulation_score': 0
        }

def calculate_manipulation_risk(df, ticker):
    """วิเคราะห์ความเสี่ยงการปั่นหุ้น"""
    try:
        # Count volume spikes
        avg_volume = df['Volume'].rolling(20).mean()
        volume_spikes = ((df['Volume'] / avg_volume) > 3).sum()
        
        # Count price reversals (sharp moves followed by reversals)
        price_change = df['Close'].pct_change()
        big_moves = abs(price_change) > 0.05  # >5% moves
        reversals = 0
        for i in range(1, len(price_change)):
            if big_moves.iloc[i-1] and big_moves.iloc[i]:
                if price_change.iloc[i-1] * price_change.iloc[i] < 0:  # Opposite direction
                    reversals += 1
        
        # Calculate manipulation score
        manipulation_score = min(100, (volume_spikes * 10) + (reversals * 15))
        
        if manipulation_score > 70:
            risk_level = "สูง"
        elif manipulation_score > 40:
            risk_level = "ปานกลาง"
        else:
            risk_level = "ต่ำ"
        
        return {
            'risk_level': risk_level,
            'manipulation_score': manipulation_score,
            'volume_spikes': volume_spikes,
            'price_reversals': reversals
        }
    except:
        return {
            'risk_level': 'ต่ำ',
            'manipulation_score': 0,
            'volume_spikes': 0,
            'price_reversals': 0
        }

def calculate_dividend_impact(ticker):
    """วิเคราะห์ผลกระทบจากปันผล (ข้อมูลจำลอง)"""
    try:
        # สำหรับการทำงานพื้นฐาน - ในระบบจริงจะดึงข้อมูลจาก API
        return {
            'has_dividend': False,
            'dividend_yield': 0.0,
            'avg_ex_dividend_impact': 0.0,
            'dividend_frequency': 0
        }
    except:
        return {
            'has_dividend': False,
            'dividend_yield': 0.0,
            'avg_ex_dividend_impact': 0.0,
            'dividend_frequency': 0
        }

def create_stock_chart(ticker, df_stock, support_level, resistance_level, best_strategy, signals_today):
    """สร้างกราฟแบบ interactive สำหรับหุ้นที่เลือก"""
    try:
        # สร้าง subplot สำหรับราคาและปริมาณ
        fig = make_subplots(
            rows=3, cols=1,
            subplot_titles=[f'{ticker} - กราฟราคาและสัญญาณการเทรด', 'RSI', 'ปริมาณการซื้อขาย'],
            vertical_spacing=0.08,
            row_heights=[0.6, 0.2, 0.2],
            shared_xaxes=True
        )
        
        # กราฟเทียน (Candlestick)
        fig.add_trace(
            go.Candlestick(
                x=df_stock.index,
                open=df_stock['Open'],
                high=df_stock['High'], 
                low=df_stock['Low'],
                close=df_stock['Close'],
                name='ราคา',
                increasing_line_color='#00ff88',
                decreasing_line_color='#ff4444'
            ),
            row=1, col=1
        )
        
        # เส้น EMA
        if 'EMA9' in df_stock.columns:
            fig.add_trace(
                go.Scatter(
                    x=df_stock.index,
                    y=df_stock['EMA9'],
                    mode='lines',
                    name='EMA9',
                    line=dict(color='orange', width=1)
                ),
                row=1, col=1
            )
        
        if 'EMA21' in df_stock.columns:
            fig.add_trace(
                go.Scatter(
                    x=df_stock.index,
                    y=df_stock['EMA21'],
                    mode='lines',
                    name='EMA21',
                    line=dict(color='blue', width=1)
                ),
                row=1, col=1
            )
        
        # แนวรับ-แนวต้าน
        if support_level and not np.isnan(support_level):
            fig.add_hline(
                y=support_level,
                line_dash="dot",
                line_color="green",
                annotation_text=f"แนวรับ: {support_level:.2f}",
                annotation_position="top left",
                row=1, col=1
            )
        
        if resistance_level and not np.isnan(resistance_level):
            fig.add_hline(
                y=resistance_level,
                line_dash="dot", 
                line_color="red",
                annotation_text=f"แนวต้าน: {resistance_level:.2f}",
                annotation_position="bottom left",
                row=1, col=1
            )
        
        # จุดสัญญาณจากกลยุทธ์
        strategy_columns = [f'Strat{i}' for i in range(1, 9)]
        signal_points = []
        
        for col in strategy_columns:
            if col in df_stock.columns:
                signals = df_stock[df_stock[col] == True]
                if not signals.empty:
                    # สีของจุดตามกลยุทธ์
                    colors = {
                        'Strat1': '#ff6b6b', 'Strat2': '#4ecdc4', 'Strat3': '#45b7d1', 'Strat4': '#96ceb4',
                        'Strat5': '#feca57', 'Strat6': '#ff9ff3', 'Strat7': '#54a0ff', 'Strat8': '#5f27cd'
                    }
                    
                    fig.add_trace(
                        go.Scatter(
                            x=signals.index,
                            y=signals['Close'],
                            mode='markers',
                            name=f'กลยุทธ์ {col[-1]}',
                            marker=dict(
                                color=colors.get(col, '#333333'),
                                size=8,
                                symbol='triangle-up'
                            ),
                            showlegend=True
                        ),
                        row=1, col=1
                    )
        
        # สัญญาณล่าสุด (วันนี้)
        today_signals = [s for s in signals_today if s['Ticker'] == ticker]
        if today_signals:
            latest_signal = today_signals[0]
            current_price = latest_signal['Current_Price']
            suggested_entry = latest_signal.get('Suggested_Entry', current_price)
            target_tp = latest_signal.get('Target_TP', current_price * 1.05)
            initial_stop = latest_signal.get('Initial_Stop', current_price * 0.97)
            
            # จุดเข้าแนะนำ
            fig.add_trace(
                go.Scatter(
                    x=[df_stock.index[-1]],
                    y=[suggested_entry],
                    mode='markers+text',
                    name='จุดเข้าแนะนำ',
                    marker=dict(color='lime', size=15, symbol='star'),
                    text=[f'เข้า: {suggested_entry:.2f}'],
                    textposition="top center",
                    showlegend=True
                ),
                row=1, col=1
            )
            
            # เป้าหมาย Take Profit
            fig.add_hline(
                y=target_tp,
                line_dash="dash",
                line_color="lime",
                annotation_text=f"Take Profit: {target_tp:.2f}",
                annotation_position="top right",
                row=1, col=1
            )
            
            # Stop Loss
            fig.add_hline(
                y=initial_stop,
                line_dash="dash",
                line_color="red",
                annotation_text=f"Stop Loss: {initial_stop:.2f}",
                annotation_position="bottom right",
                row=1, col=1
            )
        
        # กราฟ RSI
        if 'RSI' in df_stock.columns:
            fig.add_trace(
                go.Scatter(
                    x=df_stock.index,
                    y=df_stock['RSI'],
                    mode='lines',
                    name='RSI',
                    line=dict(color='purple', width=2)
                ),
                row=2, col=1
            )
            
            # เส้น Overbought/Oversold
            fig.add_hline(y=70, line_dash="dot", line_color="red", row=2, col=1)
            fig.add_hline(y=30, line_dash="dot", line_color="green", row=2, col=1)
            fig.add_hline(y=50, line_dash="solid", line_color="gray", row=2, col=1)
        
        # กราฟปริมาณ
        colors = ['red' if close < open else 'green' for close, open in zip(df_stock['Close'], df_stock['Open'])]
        fig.add_trace(
            go.Bar(
                x=df_stock.index,
                y=df_stock['Volume'],
                name='ปริมาณ',
                marker_color=colors,
                opacity=0.7
            ),
            row=3, col=1
        )
        
        # ปริมาณเฉลี่ย
        if 'Vol_avg' in df_stock.columns:
            fig.add_trace(
                go.Scatter(
                    x=df_stock.index,
                    y=df_stock['Vol_avg'],
                    mode='lines',
                    name='ปริมาณเฉลี่ย',
                    line=dict(color='orange', width=1, dash='dot')
                ),
                row=3, col=1
            )
        
        # จัดการ layout
        fig.update_layout(
            title=f"📊 {ticker} - กลยุทธ์แนะนำ: {best_strategy}",
            xaxis_title="วันที่",
            height=800,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            hovermode='x unified'
        )
        
        # ซ่อน range selector สำหรับ subplot
        fig.update_layout(xaxis_rangeslider_visible=False)
        fig.update_yaxes(title_text="ราคา (บาท)", row=1, col=1)
        fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
        fig.update_yaxes(title_text="ปริมาณ", row=3, col=1)
        
        return fig
        
    except Exception as e:
        st.error(f"เกิดข้อผิดพลาดในการสร้างกราฟ: {e}")
        return None

def create_summary_report(df_result, signals_today):
    """สร้างรายงานสรุปผลการวิเคราะห์"""
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # สถิติรวม
        total_stocks = len(df_result)
        avg_winrate = df_result['WinRate(%)'].mean()
        best_stocks = df_result[df_result['WinRate(%)'] >= 70]
        
        # หุ้นที่น่าสนใจ
        top_performers = df_result.head(5)
        
        # สัญญาณวันนี้
        signals_count = len(signals_today)
        
        # สร้างรายงาน
        report = f"""
📊 <b>รายงานการวิเคราะห์หุ้น</b>
📅 <b>วันที่:</b> {timestamp}

📈 <b>สถิติรวม:</b>
• จำนวนหุ้นทั้งหมด: {total_stocks}
• Win Rate เฉลี่ย: {avg_winrate:.1f}%
• หุ้นที่มี Win Rate ≥ 70%: {len(best_stocks)}
• สัญญาณการซื้อวันนี้: {signals_count}

🎯 <b>หุ้นที่น่าสนใจ (Top 5):</b>
"""
        
        for i, stock in top_performers.iterrows():
            trend_info = ""
            if 'Hold_Recommendation' in stock:
                trend_info = f" | {stock['Hold_Recommendation']}"
            
            risk_info = ""
            if 'Manipulation_Risk' in stock:
                risk_info = f" | ความเสี่ยง: {stock['Manipulation_Risk']}"
                
            report += f"""
{stock['Ticker']}: Win Rate {stock['WinRate(%)']:.1f}% | ราคา {stock['Close']:.2f}{trend_info}{risk_info}
"""

        if signals_count > 0:
            report += f"\n🔔 <b>สัญญาณการซื้อวันนี้:</b>\n"
            for signal in signals_today[:10]:  # แสดงแค่ 10 อันดับแรก
                report += f"{signal['Ticker']}: {signal['Strategy']} | ราคา {signal['Current_Price']:.2f}\n"
        
        return report
    except Exception as e:
        return f"Error creating report: {e}"

def fetch_stock_news(ticker, company_name=None, max_articles=5):
    """ดึงข่าวล่าสุดของบริษัท"""
    try:
        news_articles = []
        
        # ลบ .BK สำหรับการค้นหาข่าว
        search_ticker = ticker.replace('.BK', '')
        
        # แหล่งข่าวไทย
        thai_sources = [
            f"https://feeds.thunhoon.com/rss/news",
            f"https://www.settrade.com/C04_01_stock_quote_p1.jsp?txtSymbol={search_ticker}",
            f"https://www.thunhoon.com/tag/{search_ticker}/"
        ]
        
        # แหล่งข่าวสากล
        international_sources = [
            f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}",
            f"https://finance.yahoo.com/quote/{ticker}/news"
        ]
        
        # ดึงข่าวจาก RSS feeds
        for source in thai_sources + international_sources:
            try:
                if 'rss' in source or 'feeds' in source:
                    feed = feedparser.parse(source)
                    for entry in feed.entries[:3]:  # เอาแค่ 3 ข่าวต่อแหล่ง
                        news_articles.append({
                            'title': entry.title,
                            'link': entry.link,
                            'published': entry.get('published', ''),
                            'summary': entry.get('summary', ''),
                            'source': source
                        })
            except Exception as e:
                continue
        
        # ถ้าไม่มีข่าวจาก RSS ให้ลองค้นหาจาก Google News
        if len(news_articles) < 3:
            # ใช้ Google News API ผ่าน RSS
            google_news_url = f"https://news.google.com/rss/search?q={search_ticker}+หุ้น&hl=th&gl=TH"
            try:
                feed = feedparser.parse(google_news_url)
                for entry in feed.entries[:max_articles]:
                    news_articles.append({
                        'title': entry.title,
                        'link': entry.link,
                        'published': entry.get('published', ''),
                        'summary': entry.get('summary', entry.title),
                        'source': 'Google News'
                    })
            except:
                pass
        
        return news_articles[:max_articles]
    
    except Exception as e:
        return []

def analyze_news_sentiment_basic(news_articles, ticker):
    """วิเคราะห์ข่าวแบบพื้นฐาน (ไม่เสียค่าใช้จ่าย)"""
    try:
        # คำที่บ่งบอกข่าวบวก
        positive_words = [
            'เพิ่ม', 'ขึ้น', 'โต', 'กำไร', 'ดี', 'สูง', 'แข็งแกร่ง', 'เติบโต', 'ปรับขึ้น',
            'บวก', 'มั่นใจ', 'แนวโน้มดี', 'ผลงานดี', 'รายได้เพิ่ม', 'ยอดขายเพิ่ม',
            'expand', 'growth', 'profit', 'increase', 'strong', 'positive', 'good',
            'ลงทุน', 'พัฒนา', 'ขยาย', 'มีแนวโน้ม', 'คาดการณ์ดี'
        ]
        
        # คำที่บ่งบอกข่าวลบ
        negative_words = [
            'ลด', 'ลง', 'ขาดทุน', 'แย่', 'ต่ำ', 'อ่อนแอ', 'หด', 'ปรับลง', 'ลบ',
            'กังวล', 'ความเสี่ยง', 'ปัญหา', 'วิกฤต', 'ขาดดุล', 'รายได้ลด',
            'decrease', 'loss', 'weak', 'negative', 'bad', 'decline', 'drop',
            'เลิก', 'หยุด', 'ยกเลิก', 'ปิด', 'ล้มเหลว'
        ]
        
        analyzed_news = []
        total_score = 0
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        for article in news_articles:
            title = article['title'].lower()
            summary = article.get('summary', '').lower()
            content = f"{title} {summary}"
            
            # นับคำบวกและลบ
            pos_count = sum(1 for word in positive_words if word in content)
            neg_count = sum(1 for word in negative_words if word in content)
            
            # คำนวณคะแนน
            if pos_count > neg_count:
                score = min(5, pos_count - neg_count)  # คะแนนบวก 1-5
                impact = 'positive'
                positive_count += 1
            elif neg_count > pos_count:
                score = max(-5, -(neg_count - pos_count))  # คะแนนลบ -1 ถึง -5
                impact = 'negative'
                negative_count += 1
            else:
                score = 0
                impact = 'neutral'
                neutral_count += 1
            
            # สร้างสรุปแบบง่าย
            if impact == 'positive':
                reasoning = f"พบคำบวก {pos_count} คำ เช่น การเติบโต, กำไร, เพิ่มขึ้น"
            elif impact == 'negative':
                reasoning = f"พบคำลบ {neg_count} คำ เช่น ลดลง, ขาดทุน, ปัญหา"
            else:
                reasoning = "ข่าวเป็นกลาง ไม่มีคำบ่งบอกทิศทางชัดเจน"
            
            analyzed_news.append({
                'title': article['title'],
                'score': score,
                'impact': impact,
                'summary': article.get('summary', 'ไม่มีสรุป')[:100] + "...",
                'reasoning': reasoning,
                'link': article.get('link', '')
            })
            
            total_score += score
        
        # คำนวณคะแนนรวม
        overall_score = total_score / len(analyzed_news) if analyzed_news else 0
        
        if overall_score > 1:
            trend = "บวกเล็กน้อย"
        elif overall_score >= 2:
            trend = "บวกมาก"
        elif overall_score < -1:
            trend = "ลบเล็กน้อย"
        elif overall_score <= -2:
            trend = "ลบมาก"
        else:
            trend = "เป็นกลาง"
        
        # เรียงข่าวตามคะแนน
        key_news = sorted(analyzed_news, key=lambda x: abs(x['score']), reverse=True)[:3]
        
        return {
            'overall_score': round(overall_score, 2),
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'key_news': key_news,
            'trend': trend,
            'all_news': analyzed_news,
            'analysis_type': 'basic'
        }
        
    except Exception as e:
        return {
            'overall_score': 0,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'key_news': [],
            'trend': f'ข้อผิดพลาด: {str(e)}',
            'all_news': [],
            'analysis_type': 'error'
        }

def analyze_news_sentiment(news_articles, ticker):
    """วิเคราะห์ความรู้สึกและผลกระทบของข่าว"""
    try:
        if not OPENAI_AVAILABLE or not os.getenv("OPENAI_API_KEY"):
            # ใช้การวิเคราะห์แบบพื้นฐานแทน
            return analyze_news_sentiment_basic(news_articles, ticker)
        
        # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
        # do not change this unless explicitly requested by the user
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        
        analyzed_news = []
        total_score = 0
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        for article in news_articles[:5]:  # วิเคราะห์แค่ 5 ข่าวแรก
            try:
                # สร้าง prompt สำหรับวิเคราะห์
                prompt = f"""
                วิเคราะห์ข่าวนี้และประเมินผลกระทบต่อราคาหุ้น {ticker}:
                
                หัวข้อ: {article['title']}
                เนื้อหา: {article.get('summary', '')}
                
                ให้คะแนนผลกระทบ:
                -10 ถึง -5: ส่งผลลบมาก (ราคาหุ้นอาจลดลง > 5%)
                -4 ถึง -1: ส่งผลลบปานกลาง (ราคาหุ้นอาจลดลง 1-5%)
                0: ไม่มีผลกระทบ หรือเป็นกลาง
                1 ถึง 4: ส่งผลบวกปานกลาง (ราคาหุ้นอาจเพิ่มขึ้น 1-5%)
                5 ถึง 10: ส่งผลบวกมาก (ราคาหุ้นอาจเพิ่มขึ้น > 5%)
                
                ตอบกลับในรูปแบบ JSON:
                {
                    "score": [คะแนน -10 ถึง 10],
                    "impact": "[positive/negative/neutral]",
                    "summary": "[สรุปข่าวเป็นภาษาไทย 1-2 ประโยค]",
                    "reasoning": "[เหตุผลการให้คะแนนเป็นภาษาไทย]"
                }
                """
                
                response = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                    max_tokens=500
                )
                
                result = json.loads(response.choices[0].message.content)
                score = result.get('score', 0)
                impact = result.get('impact', 'neutral')
                
                analyzed_news.append({
                    'title': article['title'],
                    'score': score,
                    'impact': impact,
                    'summary': result.get('summary', ''),
                    'reasoning': result.get('reasoning', ''),
                    'link': article.get('link', '')
                })
                
                total_score += score
                if impact == 'positive':
                    positive_count += 1
                elif impact == 'negative':
                    negative_count += 1
                else:
                    neutral_count += 1
                    
            except Exception as e:
                # ถ้าวิเคราะห์ไม่ได้ ให้เป็น neutral
                analyzed_news.append({
                    'title': article['title'],
                    'score': 0,
                    'impact': 'neutral',
                    'summary': article.get('summary', ''),
                    'reasoning': 'ไม่สามารถวิเคราะห์ได้',
                    'link': article.get('link', '')
                })
                neutral_count += 1
        
        # คำนวณคะแนนรวมและแนวโน้ม
        overall_score = total_score / len(analyzed_news) if analyzed_news else 0
        
        if overall_score > 2:
            trend = "บวกมาก"
        elif overall_score > 0:
            trend = "บวกเล็กน้อย"
        elif overall_score < -2:
            trend = "ลบมาก"
        elif overall_score < 0:
            trend = "ลบเล็กน้อย"
        else:
            trend = "เป็นกลาง"
        
        # เรียงข่าวตามคะแนนผลกระทบ
        key_news = sorted(analyzed_news, key=lambda x: abs(x['score']), reverse=True)[:3]
        
        return {
            'overall_score': round(overall_score, 2),
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'key_news': key_news,
            'trend': trend,
            'all_news': analyzed_news
        }
        
    except Exception as e:
        return {
            'overall_score': 0,
            'positive_count': 0,
            'negative_count': 0,
            'neutral_count': 0,
            'key_news': [],
            'trend': f'ข้อผิดพลาด: {str(e)}',
            'all_news': []
        }

# Main analysis button
if st.button("🚀 Run Backtest Analysis", type="primary"):
    # Initialize session state for results
    if 'results' not in st.session_state:
        st.session_state.results = []
    if 'signals_today' not in st.session_state:
        st.session_state.signals_today = []

    # Clear previous results
    st.session_state.results = []
    st.session_state.signals_today = []

    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()

    # Results containers
    results = []
    signals_today = []
    failed_tickers = []

    # Get ticker list based on market type
    if market_type == "Thai SET 100 (Auto)":
        if tickers_input.strip():
            tickers = [ticker.strip() for ticker in tickers_input.split('\n') if ticker.strip()]
        else:
            tickers = DEFAULT_TICKERS
    elif market_type == "Gold & Forex":
        if tickers_input.strip():
            # Parse comma-separated values for Gold & Forex
            tickers = [ticker.strip() for ticker in tickers_input.split(',') if ticker.strip()]
        else:
            # Default Gold & Forex symbols
            tickers = list(FOREX_GOLD_SYMBOLS.keys())
    elif market_type == "US Stocks":
        if tickers_input.strip():
            # Parse comma-separated values for US stocks
            tickers = [ticker.strip() for ticker in tickers_input.split(',') if ticker.strip()]
        else:
            # Default US stocks - Tech Giants
            tickers = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "META", "NFLX", "NVDA"]
    else:  # Custom Input
        tickers = [ticker.strip() for ticker in tickers_input.split('\n') if ticker.strip()]
    
    # Process each ticker
    for i, ticker in enumerate(tickers):
        try:
            status_text.text(f"Processing {ticker}... ({i+1}/{len(tickers)})")
            progress_bar.progress((i + 1) / len(tickers))

            # Fetch data using unified function
            df = fetch_stock_data(ticker, period, timeframe, data_source, market_type)

            if df is None or df.empty:
                failed_tickers.append(f"{ticker} - ไม่มีข้อมูล")
                continue
                
            # Check if data is too short
            if len(df) < 50:
                failed_tickers.append(f"{ticker} - ข้อมูลไม่เพียงพอ ({len(df)} วัน)")
                continue

            # Fix MultiIndex columns issue - flatten the columns
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.droplevel(1)  # Remove ticker level, keep price type

            # Ensure column names are correct
            df.columns = [col.strip() for col in df.columns]

            # Check required columns exist
            required_cols = ['Close', 'High', 'Low', 'Open', 'Volume']
            missing_cols = [col for col in required_cols if col not in df.columns]
            if missing_cols:
                failed_tickers.append(f"{ticker} - ข้อมูลไม่ครบ: missing {missing_cols}")
                continue

            # Calculate indicators
            df['EMA9'] = df['Close'].ewm(span=9).mean()
            df['EMA21'] = df['Close'].ewm(span=21).mean()
            
            # Advanced Analytics
            trend_analysis = analyze_long_short_trend(df)
            volume_analysis = analyze_volume_patterns(df)
            manipulation_score = detect_manipulation(df)
            dividend_impact = analyze_dividend_impact(ticker, df)
            df['EMA89'] = df['Close'].ewm(span=89).mean()
            df['RSI'] = RSIIndicator(df['Close']).rsi()

            macd = MACD(df['Close'])
            df['MACD_diff'] = macd.macd_diff()
            df['MACD_cross'] = (df['MACD_diff'] > 0) & (df['MACD_diff'].shift(1) <= 0)

            bb = BollingerBands(df['Close'])
            df['BB_width'] = bb.bollinger_hband() - bb.bollinger_lband()
            df['Vol_avg'] = df['Volume'].rolling(20).mean()

            df.dropna(inplace=True)

            # Check if we have enough data after calculating indicators
            if len(df) < 20:
                failed_tickers.append(f"{ticker} - ข้อมูลไม่เพียงพอหลังคำนวณ indicators ({len(df)} จุด)")
                continue

            # Calculate additional indicators for better strategies
            df['RSI_MA'] = df['RSI'].rolling(5).mean()
            df['Price_above_EMA9'] = df['Close'] > df['EMA9']
            df['Volume_ratio'] = df['Volume'] / df['Vol_avg']
            df['BB_position'] = (df['Close'] - bb.bollinger_lband()) / (bb.bollinger_hband() - bb.bollinger_lband())
            
            # Advanced technical indicators for improved accuracy
            # 1. Stochastic Oscillator
            def calculate_stochastic(high, low, close, k_period=14, d_period=3):
                lowest_low = low.rolling(window=k_period).min()
                highest_high = high.rolling(window=k_period).max()
                k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
                d_percent = k_percent.rolling(window=d_period).mean()
                return k_percent, d_percent
            
            # 2. Williams %R
            def calculate_williams_r(high, low, close, period=14):
                highest_high = high.rolling(window=period).max()
                lowest_low = low.rolling(window=period).min()
                wr = -100 * ((highest_high - close) / (highest_high - lowest_low))
                return wr
            
            # 3. Commodity Channel Index (CCI)
            def calculate_cci(high, low, close, period=20):
                tp = (high + low + close) / 3
                sma_tp = tp.rolling(window=period).mean()
                mad = tp.rolling(window=period).apply(lambda x: np.mean(np.abs(x - np.mean(x))))
                cci = (tp - sma_tp) / (0.015 * mad)
                return cci
            
            # 4. Money Flow Index (MFI)
            def calculate_mfi(high, low, close, volume, period=14):
                typical_price = (high + low + close) / 3
                money_flow = typical_price * volume
                positive_flow = money_flow.where(typical_price > typical_price.shift(1), 0)
                negative_flow = money_flow.where(typical_price < typical_price.shift(1), 0)
                pos_mf = positive_flow.rolling(window=period).sum()
                neg_mf = negative_flow.rolling(window=period).sum()
                mfi_ratio = pos_mf / neg_mf
                mfi = 100 - (100 / (1 + mfi_ratio))
                return mfi
            
            # 5. Average True Range (ATR) for volatility
            def calculate_atr(high, low, close, period=14):
                high_low = high - low
                high_close = np.abs(high - close.shift())
                low_close = np.abs(low - close.shift())
                ranges = pd.concat([high_low, high_close, low_close], axis=1)
                true_range = ranges.max(axis=1)
                atr = true_range.rolling(window=period).mean()
                return atr
            
            # Timeframe-adjusted parameters
            if timeframe in ['5m', '15m', '30m']:
                # Intraday - faster periods
                stoch_k, stoch_d = 9, 3
                williams_period = 9
                cci_period = 14
                mfi_period = 10
                atr_period = 7
            elif timeframe in ['1h', '4h']:
                # Medium-term
                stoch_k, stoch_d = 14, 3
                williams_period = 14
                cci_period = 20
                mfi_period = 14
                atr_period = 10
            else:
                # Daily and above
                stoch_k, stoch_d = 14, 3
                williams_period = 14
                cci_period = 20
                mfi_period = 14
                atr_period = 14
            
            # Calculate advanced indicators
            df['Stoch_K'], df['Stoch_D'] = calculate_stochastic(df['High'], df['Low'], df['Close'], stoch_k, stoch_d)
            df['Williams_R'] = calculate_williams_r(df['High'], df['Low'], df['Close'], williams_period)
            df['CCI'] = calculate_cci(df['High'], df['Low'], df['Close'], cci_period)
            df['MFI'] = calculate_mfi(df['High'], df['Low'], df['Close'], df['Volume'], mfi_period)
            df['ATR'] = calculate_atr(df['High'], df['Low'], df['Close'], atr_period)
            df['ATR_Percent'] = (df['ATR'] / df['Close']) * 100
            
            # Rate of Change (ROC) for momentum
            roc_period = 10 if timeframe in ['5m', '15m'] else 14
            df['ROC'] = ((df['Close'] - df['Close'].shift(roc_period)) / df['Close'].shift(roc_period)) * 100
            
            # Momentum
            df['Momentum'] = df['Close'] / df['Close'].shift(10) * 100
            
            # Price channels
            df['High_Channel'] = df['High'].rolling(20).max()
            df['Low_Channel'] = df['Low'].rolling(20).min()
            df['Channel_Position'] = (df['Close'] - df['Low_Channel']) / (df['High_Channel'] - df['Low_Channel'])
            
            # Volume-weighted moving average
            df['VWMA'] = (df['Close'] * df['Volume']).rolling(20).sum() / df['Volume'].rolling(20).sum()
            
            # Trend strength indicator
            df['Trend_Strength'] = df['Close'].rolling(20).apply(lambda x: stats.linregress(range(len(x)), x)[0] * 100)
            
            # Dynamic Support and Resistance based on timeframe
            def find_support_resistance_dynamic(prices, timeframe):
                """Find support and resistance levels with timeframe-adjusted lookback periods"""
                # Adjust lookback periods based on timeframe
                timeframe_settings = {
                    '5m': {'lookback': 20, 'recent_periods': 15},    # Very short-term
                    '15m': {'lookback': 30, 'recent_periods': 20},   # Short-term  
                    '30m': {'lookback': 40, 'recent_periods': 25},   # Short-term
                    '1h': {'lookback': 50, 'recent_periods': 30},    # Medium-term
                    '4h': {'lookback': 75, 'recent_periods': 40},    # Medium-term
                    '1d': {'lookback': 100, 'recent_periods': 50}    # Long-term
                }
                
                settings = timeframe_settings.get(timeframe, {'lookback': 50, 'recent_periods': 30})
                lookback = min(settings['lookback'], len(prices))
                recent_periods = min(settings['recent_periods'], len(prices))
                
                # Find recent support (lowest low) and resistance (highest high)
                recent_support = prices.tail(recent_periods).min()
                recent_resistance = prices.tail(recent_periods).max()
                
                return recent_support, recent_resistance
            
            support, resistance = find_support_resistance_dynamic(df['Close'], timeframe)
            df['Support'] = support
            df['Resistance'] = resistance
            
            # Calculate distance from support/resistance
            df['Distance_to_Support'] = ((df['Close'] - df['Support']) / df['Close']) * 100
            df['Distance_to_Resistance'] = ((df['Resistance'] - df['Close']) / df['Close']) * 100
            
            # Dynamic abnormal volume detection based on timeframe
            def get_volume_thresholds(timeframe):
                """Get volume and price change thresholds based on timeframe"""
                thresholds = {
                    '5m': {'volume_multiplier': 3.0, 'price_change': 1.0},    # Higher sensitivity for 5m
                    '15m': {'volume_multiplier': 2.5, 'price_change': 1.5},   # Medium sensitivity
                    '30m': {'volume_multiplier': 2.0, 'price_change': 2.0},   # Standard
                    '1h': {'volume_multiplier': 2.0, 'price_change': 2.5},    # Standard
                    '4h': {'volume_multiplier': 1.8, 'price_change': 3.0},    # Lower sensitivity 
                    '1d': {'volume_multiplier': 1.5, 'price_change': 4.0}     # Much lower sensitivity
                }
                return thresholds.get(timeframe, {'volume_multiplier': 2.0, 'price_change': 2.0})
            
            volume_settings = get_volume_thresholds(timeframe)
            
            # Detect abnormal volume during price movements with dynamic thresholds
            df['Price_Change'] = df['Close'].pct_change() * 100
            df['Volume_Spike'] = df['Volume_ratio'] > volume_settings['volume_multiplier']
            df['Abnormal_Buy_Pressure'] = (df['Price_Change'] < -volume_settings['price_change']) & df['Volume_Spike']  # Price down but high volume
            df['Abnormal_Sell_Pressure'] = (df['Price_Change'] > volume_settings['price_change']) & df['Volume_Spike']  # Price up but high volume

            # Define improved strategies with multiple confirmation signals
            # Adjust strategy sensitivity based on trading mode
            if trading_mode == "Aggressive (Trade เยอะ)":
                rsi_threshold = 55
                volume_threshold = 0.7
                stoch_threshold = 40
                williams_threshold = -60
            elif trading_mode == "Conservative (ปลอดภัย)":
                rsi_threshold = 40
                volume_threshold = 1.2
                stoch_threshold = 25
                williams_threshold = -75
            else:  # Standard
                rsi_threshold = 50
                volume_threshold = 0.8
                stoch_threshold = 35
                williams_threshold = -65
            
            # Strategy 1: Multi-Oscillator Reversal (ปรับตามโหมด)
            df['Strat1'] = (
                (df['RSI'] < rsi_threshold) &                          # RSI oversold (ปรับตามโหมด)
                ((df['Stoch_K'] < stoch_threshold) | (df['Williams_R'] < williams_threshold)) &  # เปลี่ยนเป็น OR
                (df['RSI'] > df['RSI'].shift(1)) &          # RSI starting to rise
                ((df['EMA9'] > df['EMA21']) | (df['Close'] > df['VWMA'])) &  # เปลี่ยนเป็น OR
                (df['Volume_ratio'] > volume_threshold)                  # ปรับตามโหมด
            )

            # Strategy 2: MACD + Multi-Momentum Confirmation (ปรับตามโหมด)
            if trading_mode == "Aggressive (Trade เยอะ)":
                mfi_min, mfi_max = 30, 90
                rsi_min, rsi_max = 30, 80
                roc_threshold = -2
                vol_ratio2 = 0.8
            elif trading_mode == "Conservative (ปลอดภัย)":
                mfi_min, mfi_max = 40, 80
                rsi_min, rsi_max = 40, 70
                roc_threshold = 1
                vol_ratio2 = 1.3
            else:  # Standard
                mfi_min, mfi_max = 35, 85
                rsi_min, rsi_max = 35, 75
                roc_threshold = -1
                vol_ratio2 = 1.0
                
            df['Strat2'] = (
                df['MACD_cross'] &                          # MACD crossing positive
                (df['Volume_ratio'] > vol_ratio2) &         # ปรับตามโหมด
                ((df['MFI'] > mfi_min) & (df['MFI'] < mfi_max)) &     # ปรับตามโหมด
                ((df['RSI'] > rsi_min) & (df['RSI'] < rsi_max)) &     # ปรับตามโหมด
                (df['ROC'] > roc_threshold)                 # ปรับตามโหมด
            )

            # Strategy 3: Bollinger Bands + Channel Breakout (ปรับตามโหมด)
            if trading_mode == "Aggressive (Trade เยอะ)":
                bb_pos_threshold = 0.6
                vol_ratio3 = 0.8
                rsi3_min, rsi3_max = 25, 80
                mfi3_threshold = 20
            elif trading_mode == "Conservative (ปลอดภัย)":
                bb_pos_threshold = 0.4
                vol_ratio3 = 1.1
                rsi3_min, rsi3_max = 35, 70
                mfi3_threshold = 35
            else:  # Standard
                bb_pos_threshold = 0.5
                vol_ratio3 = 0.9
                rsi3_min, rsi3_max = 30, 75
                mfi3_threshold = 25
                
            df['Strat3'] = (
                (df['BB_position'] < bb_pos_threshold) &    # ปรับตามโหมด
                ((df['BB_position'] > df['BB_position'].shift(1)) | 
                 (df['Channel_Position'] > df['Channel_Position'].shift(1))) &  # เปลี่ยนเป็น OR
                (df['Volume_ratio'] > vol_ratio3) &         # ปรับตามโหมด
                ((df['RSI'] > rsi3_min) & (df['RSI'] < rsi3_max)) &     # ปรับตามโหมด
                (df['MFI'] > mfi3_threshold)                # ปรับตามโหมด
            )

            # Strategy 4: Multi-Timeframe Momentum Convergence
            df['Strat4'] = (
                (df['Close'] > df['EMA9']) &                # Above short EMA
                (df['EMA9'] > df['EMA21']) &                # EMAs aligned
                (df['Close'] > df['EMA89']) &               # Above long EMA (strong trend)
                (df['Momentum'] > 100) &                    # Positive momentum
                (df['ROC'] > 2) &                           # Strong rate of change
                (df['Trend_Strength'] > 0.5) &             # Strong trend
                (df['Stoch_K'] > 50) & (df['Stoch_D'] > 50) &  # Stochastic bullish
                (df['CCI'] > 0) &                           # CCI positive
                (df['Volume_ratio'] > 1.0) &                # Volume support
                (df['ATR_Percent'] < 8)                     # Not too volatile
            )

            # Strategy 5: Advanced Mean Reversion with Multiple Confirmations
            df['Strat5'] = (
                (df['RSI'] < 40) &                          # Oversold RSI
                (df['Stoch_K'] < 25) &                      # Oversold Stochastic
                (df['Williams_R'] < -75) &                  # Oversold Williams %R
                (df['BB_position'] < 0.3) &                 # Near BB lower band
                (df['Channel_Position'] < 0.3) &            # Low in price channel
                (df['Close'] > df['Low'].rolling(10).min()) & # Above recent lows
                (df['EMA21'] > df['EMA89']) &               # Long-term uptrend
                (df['MFI'] < 40) &                          # Oversold money flow
                (df['CCI'] < -100) &                        # Oversold CCI
                (df['Volume_ratio'] > 1.0) &                # Volume confirmation
                (df['ATR_Percent'] > 1.5)                   # Sufficient volatility for reversal
            )
            
            # Strategy 6: Breakout Strategy (NEW) - Dynamic based on timeframe
            def get_breakout_thresholds(timeframe):
                """Get breakout distance thresholds based on timeframe"""
                breakout_settings = {
                    '5m': {'resistance_threshold': 1.0, 'volume_multiplier': 2.0},    # Very tight for 5m
                    '15m': {'resistance_threshold': 1.5, 'volume_multiplier': 1.8},   # Tight
                    '30m': {'resistance_threshold': 2.0, 'volume_multiplier': 1.5},   # Standard
                    '1h': {'resistance_threshold': 2.5, 'volume_multiplier': 1.5},    # Standard
                    '4h': {'resistance_threshold': 3.0, 'volume_multiplier': 1.3},    # Wider for 4h
                    '1d': {'resistance_threshold': 4.0, 'volume_multiplier': 1.2}     # Widest for daily
                }
                return breakout_settings.get(timeframe, {'resistance_threshold': 2.0, 'volume_multiplier': 1.5})
            
            breakout_settings = get_breakout_thresholds(timeframe)
            
            df['Near_Resistance'] = df['Distance_to_Resistance'] < breakout_settings['resistance_threshold']
            df['Near_Support'] = df['Distance_to_Support'] < breakout_settings['resistance_threshold']
            df['Resistance_Break'] = (df['Close'] > df['Resistance']) & (df['Close'].shift(1) <= df['Resistance'])
            df['Support_Break'] = (df['Close'] < df['Support']) & (df['Close'].shift(1) >= df['Support'])
            
            # Strategy 6: Advanced Multi-Confirmation Breakout
            df['Strat6'] = (
                df['Resistance_Break'] &                    # Breaking above resistance
                (df['Volume_ratio'] > breakout_settings['volume_multiplier']) &  # Strong volume
                (df['RSI'] > 50) &                          # Momentum supporting breakout
                (df['Stoch_K'] > 50) &                      # Stochastic momentum
                (df['CCI'] > 0) &                           # Positive CCI
                (df['MFI'] > 50) &                          # Money Flow bullish
                (df['EMA9'] > df['EMA21']) &                # Short-term trend up
                (df['EMA21'] > df['EMA89']) &               # Medium-term trend up
                (df['Trend_Strength'] > 1.0) &             # Strong trend
                ~df['Abnormal_Sell_Pressure'] &             # No abnormal selling pressure
                (df['ATR_Percent'] > 1.0) & (df['ATR_Percent'] < 10)  # Reasonable volatility
            )
            
            # Strategy 7: NEW - Institutional Money Flow Strategy
            df['Price_Weighted_Volume'] = df['Close'] * df['Volume']
            df['Volume_Price_Trend'] = df['Price_Weighted_Volume'].rolling(20).apply(
                lambda x: stats.linregress(range(len(x)), x)[0]
            )
            
            df['Strat7'] = (
                (df['Volume_Price_Trend'] > 0) &            # Institutional accumulation
                (df['MFI'] > 60) &                          # Strong money flow
                (df['Close'] > df['VWMA']) &                # Above volume-weighted average
                (df['ROC'] > 1) &                           # Positive momentum
                (df['RSI'] > 55) & (df['RSI'] < 80) &       # Strong but not overbought
                (df['CCI'] > 50) &                          # Strong CCI
                (df['Trend_Strength'] > 1.0) &             # Strong trend
                (df['Volume_ratio'] > 1.3) &                # Above average volume
                (df['EMA9'] > df['EMA21']) & (df['EMA21'] > df['EMA89'])  # All EMAs aligned
            )
            
            # Strategy 8: NEW - Volatility Contraction/Expansion
            df['Volatility_Ratio'] = df['ATR'].rolling(20).std() / df['ATR'].rolling(20).mean()
            df['BB_Squeeze'] = df['BB_width'] < df['BB_width'].rolling(20).quantile(0.2)  # BB squeeze
            
            df['Strat8'] = (
                df['BB_Squeeze'] &                          # Bollinger Bands squeeze (low volatility)
                (df['ATR_Percent'] < 3) &                   # Low volatility
                (df['Volatility_Ratio'] < 0.5) &           # Volatility contraction
                (df['Volume_ratio'] > 1.5) &                # Volume expansion
                (df['Close'] > df['Close'].shift(1)) &      # Price breakout
                (df['RSI'] > 50) &                          # Momentum
                (df['MFI'] > 50) &                          # Money flow
                (df['EMA9'] > df['EMA21'])                  # Trend confirmation
            )

            # Check for current signals
            latest = df.iloc[-1]
            for strat in ['Strat1', 'Strat2', 'Strat3', 'Strat4', 'Strat5', 'Strat6', 'Strat7', 'Strat8']:
                if latest[strat]:
                    # Calculate suggested entry price based on strategy
                    current_close = float(latest['Close'])
                    
                    # Entry price calculation based on strategy type
                    if strat in ['Strat1', 'Strat5']:  # Mean reversion strategies
                        suggested_entry = current_close * 0.995  # Slightly below current price
                    elif strat in ['Strat2', 'Strat4', 'Strat7']:  # Momentum strategies
                        suggested_entry = current_close * 1.002  # Slightly above current price for momentum
                    elif strat in ['Strat3', 'Strat8']:  # Volume/volatility breakout
                        suggested_entry = current_close * 1.001  # Just above current
                    elif strat == 'Strat6':  # Resistance breakout
                        suggested_entry = float(latest['Resistance']) * 1.005  # Above resistance level
                    else:
                        suggested_entry = current_close
                    
                    # Calculate trailing stop levels
                    initial_stop = suggested_entry * (1 - sl_percent/100)  # Initial stop loss
                    trailing_stop_atr = suggested_entry * 0.985  # ATR-based trailing stop (simplified)
                    
                    signals_today.append({
                        'Ticker': ticker,
                        'Date': latest.name,
                        'Strategy': strat,
                        'Current_Price': round(current_close, 2),
                        'Suggested_Entry': round(suggested_entry, 2),
                        'Initial_Stop': round(initial_stop, 2),
                        'Trailing_Stop': round(trailing_stop_atr, 2),
                        'Target_TP': round(suggested_entry * (1 + tp_percent/100), 2),
                        'Risk_Reward': round(tp_percent/sl_percent, 2),
                        'Open': round(float(latest['Open']), 2),
                        'EMA9': round(float(latest['EMA9']), 2),
                        'EMA21': round(float(latest['EMA21']), 2),
                        'RSI': round(float(latest['RSI']), 2),
                        'MACD_diff': round(float(latest['MACD_diff']), 2),
                        'Volume': int(latest['Volume']),
                        'BB_position': round(float(latest['BB_position']), 3),
                        'Volume_ratio': round(float(latest['Volume_ratio']), 2),
                        'Support': round(float(latest['Support']), 2),
                        'Resistance': round(float(latest['Resistance']), 2),
                        'Distance_to_Support(%)': round(float(latest['Distance_to_Support']), 2),
                        'Distance_to_Resistance(%)': round(float(latest['Distance_to_Resistance']), 2),
                        'Abnormal_Buy_Pressure': bool(latest['Abnormal_Buy_Pressure']),
                        'Abnormal_Sell_Pressure': bool(latest['Abnormal_Sell_Pressure']),
                    })

            # Enhanced Backtest with max high analysis
            df['Signal'] = df['Strat1'] | df['Strat2'] | df['Strat3'] | df['Strat4'] | df['Strat5'] | df['Strat6'] | df['Strat7'] | df['Strat8']

            # Track overall performance with detailed analysis
            total_wins = total_losses = 0
            total_max_gains = 0
            total_actual_gains = 0
            max_gain_opportunities = []
            strategy_performance = {f'Strat{i}': {'wins': 0, 'losses': 0, 'max_gains': []} for i in range(1, 9)}

            for j in range(len(df) - 1):
                if df['Signal'].iloc[j]:
                    entry = df['Close'].iloc[j]

                    # Track which strategy triggered
                    active_strategies = []
                    for strat_num in range(1, 9):
                        if df[f'Strat{strat_num}'].iloc[j]:
                            active_strategies.append(f'Strat{strat_num}')

                    # Find maximum high and exit result in next 10 periods (or until SL)
                    max_high_reached = entry
                    trade_result = None
                    exit_price = entry
                    periods_held = 0

                    for k in range(j + 1, min(j + 21, len(df))):  # เพิ่มช่วงการมอง Look ahead เป็น 20 periods
                        high = df['High'].iloc[k]
                        low = df['Low'].iloc[k]
                        close = df['Close'].iloc[k]
                        periods_held += 1

                        # Track maximum high reached
                        if high > max_high_reached:
                            max_high_reached = high

                        # Check exit conditions
                        if high >= entry * (1 + tp_percent / 100):
                            trade_result = 'win'
                            exit_price = entry * (1 + tp_percent / 100)
                            total_wins += 1
                            break
                        elif low <= entry * (1 - sl_percent / 100):
                            trade_result = 'loss'
                            exit_price = entry * (1 - sl_percent / 100)
                            total_losses += 1
                            break

                    # If no exit condition met, use last close as exit
                    if trade_result is None:
                        exit_price = df['Close'].iloc[min(j + 20, len(df) - 1)]
                        if exit_price > entry:
                            trade_result = 'win'
                            total_wins += 1
                        else:
                            trade_result = 'loss' 
                            total_losses += 1

                    # Calculate gains with realistic factors
                    # Add realistic trading costs and slippage
                    brokerage_fee = 0.157  # 0.157% typical Thai brokerage fee
                    spread_cost = 0.1     # 0.1% spread cost
                    slippage_cost = 0.05  # 0.05% slippage
                    total_costs = brokerage_fee + spread_cost + slippage_cost
                    
                    # Calculate theoretical gains
                    max_possible_gain_theoretical = ((max_high_reached - entry) / entry) * 100
                    actual_gain_theoretical = ((exit_price - entry) / entry) * 100
                    
                    # Calculate realistic gains after costs
                    max_possible_gain = max_possible_gain_theoretical - total_costs
                    actual_gain = actual_gain_theoretical - total_costs
                    
                    # Ensure minimum loss doesn't exceed stop loss + costs
                    if actual_gain < -sl_percent - total_costs:
                        actual_gain = -sl_percent - total_costs

                    total_max_gains += max_possible_gain
                    total_actual_gains += actual_gain

                    # Store opportunity data
                    max_gain_opportunities.append({
                        'entry': entry,
                        'max_high': max_high_reached,
                        'exit_price': exit_price,
                        'max_gain_pct': max_possible_gain,
                        'actual_gain_pct': actual_gain,
                        'periods_held': periods_held
                    })

                    # Update strategy-specific performance
                    if trade_result:
                        for strat in active_strategies:
                            if trade_result == 'win':
                                strategy_performance[strat]['wins'] += 1
                            else:
                                strategy_performance[strat]['losses'] += 1
                            strategy_performance[strat]['max_gains'].append(max_possible_gain)

            total_trades = total_wins + total_losses
            overall_winrate = (total_wins / total_trades * 100) if total_trades > 0 else 0

            # Calculate performance metrics
            avg_max_gain = (total_max_gains / total_trades) if total_trades > 0 else 0
            avg_actual_gain = (total_actual_gains / total_trades) if total_trades > 0 else 0
            efficiency_ratio = (avg_actual_gain / avg_max_gain * 100) if avg_max_gain > 0 else 0

            # Calculate best performing strategy
            best_strategy = None
            best_winrate = 0
            best_avg_max_gain = 0
            for strat, perf in strategy_performance.items():
                strat_total = perf['wins'] + perf['losses']
                if strat_total > 0:
                    strat_winrate = (perf['wins'] / strat_total) * 100
                    strat_avg_max_gain = sum(perf['max_gains']) / len(perf['max_gains']) if perf['max_gains'] else 0

                    # Weighted score: 70% winrate + 30% max gain potential
                    composite_score = (strat_winrate * 0.7) + (min(strat_avg_max_gain, 20) * 0.3 * 5)  # Cap max gain at 20% for scoring

                    if composite_score > best_winrate and strat_total >= 3:  # At least 3 trades
                        best_winrate = composite_score
                        best_strategy = strat
                        best_avg_max_gain = strat_avg_max_gain

            # Store processed data in cache for chart display
            if 'stock_data_cache' not in st.session_state:
                st.session_state.stock_data_cache = {}
            st.session_state.stock_data_cache[ticker] = df.copy()
            
            # Calculate advanced analytics (add missing calculations)
            trend_analysis = calculate_trend_analysis(df, ticker)
            volume_analysis = calculate_volume_analysis(df, ticker) 
            manipulation_score = calculate_manipulation_risk(df, ticker)
            dividend_impact = calculate_dividend_impact(ticker)
            
            # Get latest price data
            latest_data = df.iloc[-1]

            results.append({
                'Ticker': ticker,
                'Open': round(float(latest_data['Open']), 2),
                'Close': round(float(latest_data['Close']), 2),
                'EMA9': round(float(latest_data['EMA9']), 2),
                'EMA21': round(float(latest_data['EMA21']), 2),
                'RSI': round(float(latest_data['RSI']), 2),
                'Total_Trades': total_trades,
                'Wins': total_wins,
                'Losses': total_losses,
                'WinRate(%)': round(overall_winrate, 2),
                'Avg_Max_Gain(%)': round(avg_max_gain, 2),
                'Avg_Actual_Gain(%)': round(avg_actual_gain, 2),
                'Efficiency(%)': round(efficiency_ratio, 2),
                'Best_Strategy': best_strategy or 'N/A',
                'Best_Potential(%)': round(best_avg_max_gain, 2) if best_strategy else 0,
                'Support': round(float(latest_data['Support']), 2),
                'Resistance': round(float(latest_data['Resistance']), 2),
                'Distance_to_Support(%)': round(float(latest_data['Distance_to_Support']), 2),
                'Distance_to_Resistance(%)': round(float(latest_data['Distance_to_Resistance']), 2),
                'Abnormal_Buy_Pressure': bool(latest_data['Abnormal_Buy_Pressure']),
                'Abnormal_Sell_Pressure': bool(latest_data['Abnormal_Sell_Pressure']),
                # Advanced Analytics
                'Short_Trend': trend_analysis['short_trend'],
                'Long_Trend': trend_analysis['long_trend'], 
                'Hold_Recommendation': trend_analysis['recommendation'],
                'Price_vs_MA50(%)': trend_analysis['price_vs_ma50'],
                'Price_vs_MA200(%)': trend_analysis['price_vs_ma200'],
                'Volume_Signal': volume_analysis['volume_signal'],
                'Volume_Ratio': volume_analysis['volume_ratio'],
                'Accumulation_Score': round(volume_analysis['accumulation_score'], 1),
                'Manipulation_Risk': manipulation_score['risk_level'],
                'Manipulation_Score': manipulation_score['manipulation_score'],
                'Volume_Spikes': manipulation_score['volume_spikes'],
                'Price_Reversals': manipulation_score['price_reversals'],
                'Has_Dividend': dividend_impact['has_dividend'],
                'Dividend_Yield(%)': round(dividend_impact.get('dividend_yield', 0), 2),
                'Dividend_Impact(%)': round(dividend_impact.get('avg_ex_dividend_impact', 0), 2),
                'Strat1_Trades': strategy_performance['Strat1']['wins'] + strategy_performance['Strat1']['losses'],
                'Strat2_Trades': strategy_performance['Strat2']['wins'] + strategy_performance['Strat2']['losses'],
                'Strat3_Trades': strategy_performance['Strat3']['wins'] + strategy_performance['Strat3']['losses'],
                'Strat4_Trades': strategy_performance['Strat4']['wins'] + strategy_performance['Strat4']['losses'],
                'Strat5_Trades': strategy_performance['Strat5']['wins'] + strategy_performance['Strat5']['losses'],
                'Strat6_Trades': strategy_performance['Strat6']['wins'] + strategy_performance['Strat6']['losses'],
                'Strat7_Trades': strategy_performance['Strat7']['wins'] + strategy_performance['Strat7']['losses'],
                'Strat8_Trades': strategy_performance['Strat8']['wins'] + strategy_performance['Strat8']['losses'],
                # Add individual strategy signals count for debugging
                'Strat1_Signals': int(df['Strat1'].sum()),
                'Strat2_Signals': int(df['Strat2'].sum()),
                'Strat3_Signals': int(df['Strat3'].sum()),
                'Strat4_Signals': int(df['Strat4'].sum()),
                'Strat5_Signals': int(df['Strat5'].sum()),
                'Strat6_Signals': int(df['Strat6'].sum()),
                'Strat7_Signals': int(df['Strat7'].sum()),
                'Strat8_Signals': int(df['Strat8'].sum()),
            })

        except Exception as e:
            error_msg = str(e)
            # Clean up error messages for better readability
            if "possibly delisted" in error_msg or "No data found" in error_msg:
                if "5m data not available" in error_msg or "60 days" in error_msg:
                    failed_tickers.append(f"{ticker} - ข้อมูล {timeframe} มีเฉพาะ 60 วัน")
                else:
                    failed_tickers.append(f"{ticker} - หุ้นอาจถูกถอดจากตลาด")
            elif "404" in error_msg:
                failed_tickers.append(f"{ticker} - ไม่พบข้อมูล")
            else:
                failed_tickers.append(f"{ticker} - {error_msg}")
            continue

    # Store results in session state
    st.session_state.results = results
    st.session_state.signals_today = signals_today
    st.session_state.failed_tickers = failed_tickers
    
    # Initialize stock data cache if not exists
    if 'stock_data_cache' not in st.session_state:
        st.session_state.stock_data_cache = {}

    # Clear progress indicators
    progress_bar.empty()
    status_text.empty()

    # Show success message based on market type
    if market_type == "Gold & Forex":
        st.success(f"✅ Analysis completed! Processed {len(results)} Gold & Forex pairs successfully.")
    elif market_type == "US Stocks":
        st.success(f"✅ Analysis completed! Processed {len(results)} US stocks successfully.")
    else:
        st.success(f"✅ Analysis completed! Processed {len(results)} stocks successfully.")

    if failed_tickers:
        with st.expander(f"⚠️ Failed to process {len(failed_tickers)} stocks"):
            for failed in failed_tickers:
                st.text(failed)

# Display results if available
if 'results' in st.session_state and st.session_state.results:

    # Backtest Results - Dynamic header based on market type
    if market_type == "Gold & Forex":
        st.header("📊 Gold & Forex Analysis Results")
        st.info("💰 กำลังวิเคราะห์ทองคำและสกุลเงิน - ค่าใช้จ่าย Forex มักต่ำกว่าหุ้น (~0.1-0.2%)")
    elif market_type == "US Stocks":
        st.header("📊 US Stock Analysis Results")
        st.info("🇺🇸 กำลังวิเคราะห์หุ้นสหรัฐ - ค่าใช้จ่ายอาจแตกต่างจากหุ้นไทย")
    else:
        st.header("📊 Backtest Results")

    df_result = pd.DataFrame(st.session_state.results)
    df_result = df_result.sort_values(by='WinRate(%)', ascending=False)

    # Summary metrics
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    with col1:
        st.metric("Total Stocks", len(df_result))
    with col2:
        st.metric("Avg Win Rate", f"{df_result['WinRate(%)'].mean():.1f}%")
    with col3:
        st.metric("Avg Max Potential", f"{df_result['Avg_Max_Gain(%)'].mean():.1f}%")
    with col4:
        st.metric("Avg Efficiency", f"{df_result['Efficiency(%)'].mean():.1f}%")
    with col5:
        st.metric("Best Performer", df_result.iloc[0]['Ticker'] if len(df_result) > 0 else "N/A")
    with col6:
        st.metric("Total Trades", df_result['Total_Trades'].sum())
    
    # Enhanced metrics showing support/resistance analysis
    with st.expander("📊 รายละเอียดการวิเคราะห์เพิ่มเติม"):
        # Timeframe-specific analysis information
        timeframe_info = {
            '5m': {'sr_period': '15 periods', 'volume_sens': 'สูง (3.0x)', 'price_sens': '1.0%'},
            '15m': {'sr_period': '20 periods', 'volume_sens': 'ปานกลาง (2.5x)', 'price_sens': '1.5%'},
            '30m': {'sr_period': '25 periods', 'volume_sens': 'ปกติ (2.0x)', 'price_sens': '2.0%'},
            '1h': {'sr_period': '30 periods', 'volume_sens': 'ปกติ (2.0x)', 'price_sens': '2.5%'},
            '4h': {'sr_period': '40 periods', 'volume_sens': 'ต่ำ (1.8x)', 'price_sens': '3.0%'},
            '1d': {'sr_period': '50 periods', 'volume_sens': 'ต่ำมาก (1.5x)', 'price_sens': '4.0%'}
        }
        
        current_info = timeframe_info.get(timeframe, timeframe_info['1h'])
        
        # Strategy signals analysis
        strategy_signal_stats = pd.DataFrame({
            'กลยุทธ์ 1 (RSI กลับตัว)': df_result['Strat1_Signals'],
            'กลยุทธ์ 2 (MACD + Volume)': df_result['Strat2_Signals'], 
            'กลยุทธ์ 3 (BB + Volume)': df_result['Strat3_Signals'],
            'กลยุทธ์ 4 (Momentum)': df_result['Strat4_Signals'],
            'กลยุทธ์ 5 (Mean Reversion)': df_result['Strat5_Signals'],
            'กลยุทธ์ 6 (Breakout)': df_result['Strat6_Signals']
        })
        
        strategy_totals = strategy_signal_stats.sum()
        st.markdown("**📈 สถิติสัญญาณแต่ละกลยุทธ์:**")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("กลยุทธ์ 1 (RSI กลับตัว)", strategy_totals['กลยุทธ์ 1 (RSI กลับตัว)'])
            st.metric("กลยุทธ์ 2 (MACD + Volume)", strategy_totals['กลยุทธ์ 2 (MACD + Volume)'])
        with col2:
            st.metric("กลยุทธ์ 3 (BB + Volume)", strategy_totals['กลยุทธ์ 3 (BB + Volume)'])
            st.metric("กลยุทธ์ 4 (Momentum)", strategy_totals['กลยุทธ์ 4 (Momentum)'])
        with col3:
            st.metric("กลยุทธ์ 5 (Mean Reversion)", strategy_totals['กลยุทธ์ 5 (Mean Reversion)'])
            st.metric("กลยุทธ์ 6 (Breakout)", strategy_totals['กลยุทธ์ 6 (Breakout)'])
        
        # Add explanation for strategy distribution
        if strategy_totals['กลยุทธ์ 2 (MACD + Volume)'] > strategy_totals.mean() * 1.5:
            st.warning(f"""
            **💡 สังเกต: กลยุทธ์ 2 และ 4 มีสัญญาณมากกว่ากลยุทธ์อื่น เพราะ:**
            
            **กลยุทธ์ที่มีสัญญาณมาก:**
            • กลยุทธ์ 2 (MACD): เงื่อนไขไม่เข้มงวดมาก เหมาะกับตลาดที่มีแนวโน้ม
            • กลยุทธ์ 4 (Momentum): เงื่อนไขยืดหยุ่น เหมาะกับตลาดขาขึ้น
            
            **กลยุทธ์ที่มีสัญญาณน้อย:**
            • กลยุทธ์ 1,5 (RSI กลับตัว): ต้องการสภาวะ oversold ซึ่งไม่เกิดบ่อย
            • กลยุทธ์ 3 (BB Breakout): ต้องการปริมาณสูงและตำแหน่งพิเศษ
            • กลยุทธ์ 6 (Breakout): ต้องการการทะลุแนวต้านที่แท้จริง
            
            **ข้อแนะนำ:**
            - ใช้หลายกลยุทธ์ร่วมกันเพื่อกระจายโอกาส
            - กลยุทธ์ที่มีสัญญาณน้อยมักให้ผลตอบแทนสูงกว่า
            - ปรับ timeframe หรือ period อาจช่วยเพิ่มสัญญาณ
            """)
        
        st.info(f"""
        **การตั้งค่าสำหรับ Timeframe {timeframe}:**
        - แนวรับ-แนวต้าน: คำนวณจาก {current_info['sr_period']} ล่าสุด
        - ความไวของ Volume: {current_info['volume_sens']}
        - เกณฑ์การเปลี่ยนแปลงราคา: {current_info['price_sens']}
        """)
        
        col1, col2, col3, col4 = st.columns(4)
        
        # Dynamic threshold based on timeframe
        resistance_threshold = {
            '5m': 1.0, '15m': 1.5, '30m': 2.0, '1h': 2.5, '4h': 3.0, '1d': 4.0
        }.get(timeframe, 3.0)
        
        with col1:
            near_resistance = len(df_result[df_result['Distance_to_Resistance(%)'] < resistance_threshold])
            st.metric(f"ใกล้แนวต้าน (<{resistance_threshold}%)", near_resistance)
        
        with col2:
            near_support = len(df_result[df_result['Distance_to_Support(%)'] < resistance_threshold])
            st.metric(f"ใกล้แนวรับ (<{resistance_threshold}%)", near_support)
        
        with col3:
            abnormal_buy = len(df_result[df_result['Abnormal_Buy_Pressure'] == True])
            st.metric("แรงซื้อผิดปกติ", abnormal_buy)
        
        with col4:
            abnormal_sell = len(df_result[df_result['Abnormal_Sell_Pressure'] == True])
            st.metric("แรงขายผิดปกติ", abnormal_sell)
        
        if len(df_result) > 0:
            st.write(f"**กลยุทธ์ 6 (Breakout):** หาจุดทะลุแนวต้านด้วย Volume ยืนยัน (ปรับตาม {timeframe})")
            
            if data_source == "SET Direct (Beta)":
                st.info("📡 SET Direct เป็นระบบทดลอง - ปัจจุบันใช้ Yahoo Finance เป็นหลัก")

    # Display results in table format
    st.subheader("📈 ผลการ Backtest")
    if len(df_result) > 0:
        # Sort by opportunity score for better ranking
        df_result_display = df_result.copy()
        df_result_display['Opportunity_Score'] = round(
            (df_result_display['WinRate(%)'] * 0.6) + 
            (df_result_display['Avg_Max_Gain(%)'] * 0.4), 2
        )
        df_result_display = df_result_display.sort_values(by='Opportunity_Score', ascending=False)
        
        # Select key columns for main display
        main_cols = ['Ticker', 'Open', 'Close', 'EMA9', 'EMA21', 'RSI', 'WinRate(%)', 'Avg_Max_Gain(%)', 'Efficiency(%)', 'Opportunity_Score',
                    'Support', 'Resistance', 'Distance_to_Support(%)', 'Distance_to_Resistance(%)',
                    'Total_Trades', 'Best_Strategy', 'Abnormal_Buy_Pressure', 'Abnormal_Sell_Pressure']
        
        st.dataframe(
            df_result_display[main_cols], 
            use_container_width=True,
            hide_index=True,
            column_config={
                "Open": st.column_config.NumberColumn("เปิด", format="%.2f"),
                "Close": st.column_config.NumberColumn("ปิด", format="%.2f"),
                "EMA9": st.column_config.NumberColumn("EMA9", format="%.2f"),
                "EMA21": st.column_config.NumberColumn("EMA21", format="%.2f"),
                "RSI": st.column_config.NumberColumn("RSI", format="%.1f"),
                "WinRate(%)": st.column_config.NumberColumn("Win Rate", format="%.1f%%"),
                "Avg_Max_Gain(%)": st.column_config.NumberColumn("ศักยภาพสูงสุด", format="%.1f%%"),
                "Efficiency(%)": st.column_config.NumberColumn("ประสิทธิภาพ", format="%.1f%%"),
                "Opportunity_Score": st.column_config.NumberColumn("คะแนนโอกาส", format="%.1f"),
                "Support": st.column_config.NumberColumn("แนวรับ", format="%.2f"),
                "Resistance": st.column_config.NumberColumn("แนวต้าน", format="%.2f"),
                "Distance_to_Support(%)": st.column_config.NumberColumn("ระยะแนวรับ", format="%.1f%%"),
                "Distance_to_Resistance(%)": st.column_config.NumberColumn("ระยะแนวต้าน", format="%.1f%%"),
                "Abnormal_Buy_Pressure": st.column_config.CheckboxColumn("แรงซื้อผิดปกติ"),
                "Abnormal_Sell_Pressure": st.column_config.CheckboxColumn("แรงขายผิดปกติ"),
            }
        )

    # High Win Rate Stocks - Separate Table with Advanced Analytics
    st.header(f"🎯 หุ้นที่ควรเฝ้าดู (Win Rate > {min_winrate}%)")

    high_winrate_stocks = df_result[df_result['WinRate(%)'] > min_winrate].copy()

    if not high_winrate_stocks.empty:
        # Advanced Analytics Section
        with st.expander("🔬 การวิเคราะห์ขั้นสูง", expanded=True):
            st.markdown("### 📊 การวิเคราะห์แนวโน้มและปริมาณ")
            
            # Trend and Volume Analysis
            trend_cols = ['Ticker', 'Close', 'WinRate(%)', 'Short_Trend', 'Long_Trend', 'Hold_Recommendation', 
                         'Price_vs_MA50(%)', 'Price_vs_MA200(%)', 'Volume_Signal', 'Accumulation_Score']
            
            if all(col in high_winrate_stocks.columns for col in trend_cols):
                st.dataframe(
                    high_winrate_stocks[trend_cols],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        'Short_Trend': st.column_config.TextColumn('เทรนด์สั้น', help='แนวโน้มระยะสั้น (5-20 วัน)'),
                        'Long_Trend': st.column_config.TextColumn('เทรนด์ยาว', help='แนวโน้มระยะยาว (50-200 วัน)'),
                        'Hold_Recommendation': st.column_config.TextColumn('คำแนะนำ', help='แนะนำการถือหุ้น'),
                        'Price_vs_MA50(%)': st.column_config.NumberColumn('ราคา vs MA50(%)', help='ระยะห่างจาก Moving Average 50 วัน'),
                        'Price_vs_MA200(%)': st.column_config.NumberColumn('ราคา vs MA200(%)', help='ระยะห่างจาก Moving Average 200 วัน'),
                        'Volume_Signal': st.column_config.TextColumn('สัญญาณปริมาณ', help='การวิเคราะห์ปริมาณการซื้อขาย'),
                        'Accumulation_Score': st.column_config.NumberColumn('คะแนนสะสม', help='คะแนนการสะสม/กระจาย (-100 ถึง 100)')
                    }
                )
            
            # Dividend Analysis
            dividend_cols = ['Ticker', 'Close', 'Has_Dividend', 'Dividend_Yield(%)', 'Last_Dividend_Amount', 'Dividend_Count_12m', 'Dividend_Impact(%)', 'WinRate(%)']
            dividend_stocks = high_winrate_stocks[high_winrate_stocks.get('Has_Dividend', False) == True]
            
            if len(dividend_stocks) > 0:
                st.markdown("### 💰 การวิเคราะห์ปันผล")
                
                # แสดงข้อมูลที่มีอยู่
                available_cols = [col for col in dividend_cols if col in dividend_stocks.columns]
                if available_cols:
                    st.dataframe(
                        dividend_stocks[available_cols],
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            'Dividend_Yield(%)': st.column_config.NumberColumn('ผลตอบแทนปันผล(%)', help='อัตราผลตอบแทนปันผลต่อปี'),
                            'Last_Dividend_Amount': st.column_config.NumberColumn('ปันผลครั้งล่าสุด (บาท/หุ้น)', help='จำนวนเงินปันผลต่อหุ้นครั้งล่าสุด'),
                            'Dividend_Count_12m': st.column_config.NumberColumn('จำนวนครั้งจ่าย', help='จำนวนครั้งที่จ่ายปันผลใน 12 เดือน'),
                            'Dividend_Impact(%)': st.column_config.NumberColumn('ผลกระทบปันผล(%)', help='ผลกระทบราคาเฉลี่ยหลังจ่ายปันผล')
                        }
                    )
                    
                    # แสดงสรุปข้อมูลปันผล
                    if 'Dividend_Yield(%)' in dividend_stocks.columns and 'Last_Dividend_Amount' in dividend_stocks.columns:
                        avg_yield = dividend_stocks['Dividend_Yield(%)'].mean()
                        avg_dividend = dividend_stocks['Last_Dividend_Amount'].mean()
                        st.info(f"📊 **สรุปข้อมูลปันผล:** ผลตอบแทนเฉลี่ย {avg_yield:.2f}% | ปันผลเฉลี่ย {avg_dividend:.2f} บาท/หุ้น")
                else:
                    st.warning("ไม่มีข้อมูลปันผลที่สมบูรณ์ - อาจเป็นเพราะหุ้นไม่ได้จ่ายปันผลในช่วง 12 เดือนที่ผ่านมา")
            
            # News Analysis Section
            st.markdown("### 📰 การวิเคราะห์ข่าวและผลกระทบ")
            
            # ปุ่มเลือกหุ้นสำหรับวิเคราะห์ข่าว
            if len(high_winrate_stocks) > 0:
                selected_stock = st.selectbox(
                    "เลือกหุ้นที่ต้องการวิเคราะห์ข่าว:",
                    options=high_winrate_stocks['Ticker'].tolist(),
                    help="เลือกหุ้นเพื่อดูข่าวล่าสุดและการวิเคราะห์ผลกระทบ"
                )
                
                # เลือกประเภทการวิเคราะห์
                analysis_type = st.radio(
                    "เลือกประเภทการวิเคราะห์:",
                    ["🆓 ฟรี (การวิเคราะห์พื้นฐาน)", "🤖 AI (ต้องมี OpenAI API Key)"],
                    help="ฟรี: ใช้การวิเคราะห์คำศัพท์พื้นฐาน | AI: ใช้ GPT-4o วิเคราะห์ลึก"
                )
                
                col1, col2 = st.columns([1, 1])
                with col1:
                    if st.button("🔍 วิเคราะห์ข่าว", type="secondary"):
                        with st.spinner(f"กำลังค้นหาและวิเคราะห์ข่าว {selected_stock}..."):
                            # ดึงข่าว
                            news_articles = fetch_stock_news(selected_stock)
                            
                            if news_articles:
                                # เลือกประเภทการวิเคราะห์
                                if "ฟรี" in analysis_type:
                                    sentiment_analysis = analyze_news_sentiment_basic(news_articles, selected_stock)
                                    st.info("💡 กำลังใช้การวิเคราะห์แบบฟรี - วิเคราะห์จากคำศัพท์พื้นฐาน")
                                else:
                                    sentiment_analysis = analyze_news_sentiment(news_articles, selected_stock)
                                    if sentiment_analysis.get('analysis_type') == 'basic':
                                        st.warning("⚠️ ไม่พบ OpenAI API Key - ใช้การวิเคราะห์แบบฟรีแทน")
                                
                                # แสดงสรุปผลกระทบ
                                score = sentiment_analysis['overall_score']
                                trend = sentiment_analysis['trend']
                                
                                # กำหนดสีตามคะแนน
                                if score > 2:
                                    score_color = "🟢"
                                elif score > 0:
                                    score_color = "🟡"
                                elif score < -2:
                                    score_color = "🔴"
                                elif score < 0:
                                    score_color = "🟠"
                                else:
                                    score_color = "⚪"
                                
                                st.markdown(f"### {score_color} สรุปผลกระทบจากข่าว {selected_stock}")
                                
                                col1, col2, col3, col4 = st.columns(4)
                                with col1:
                                    st.metric("คะแนนรวม", f"{score:.1f}/10")
                                with col2:
                                    st.metric("ข่าวบวก", sentiment_analysis['positive_count'])
                                with col3:
                                    st.metric("ข่าวลบ", sentiment_analysis['negative_count'])
                                with col4:
                                    st.metric("แนวโน้ม", trend)
                                
                                # แสดงข่าวสำคัญ
                                if sentiment_analysis['key_news']:
                                    st.markdown("#### 📋 ข่าวที่มีผลกระทบสูงสุด")
                                    
                                    for i, news in enumerate(sentiment_analysis['key_news'][:3], 1):
                                        impact_icon = "🟢" if news['impact'] == 'positive' else "🔴" if news['impact'] == 'negative' else "⚪"
                                        
                                        with st.expander(f"{impact_icon} {news['title']} (คะแนน: {news['score']})"):
                                            st.write(f"**สรุป:** {news['summary']}")
                                            st.write(f"**เหตุผล:** {news['reasoning']}")
                                            if news.get('link'):
                                                st.write(f"**ลิงก์:** [อ่านเพิ่มเติม]({news['link']})")
                                
                                # แสดงข่าวทั้งหมด
                                if len(sentiment_analysis['all_news']) > 3:
                                    with st.expander("📰 ข่าวทั้งหมด"):
                                        for news in sentiment_analysis['all_news']:
                                            impact_icon = "🟢" if news['impact'] == 'positive' else "🔴" if news['impact'] == 'negative' else "⚪"
                                            st.write(f"{impact_icon} **{news['title']}** (คะแนน: {news['score']})")
                                            st.write(f"   {news['summary']}")
                                            st.write("---")
                                
                                # คำแนะนำตามคะแนนข่าว
                                if score > 3:
                                    st.success("💡 **คำแนะนำ:** ข่าวดีมาก อาจพิจารณาเพิ่มสัดส่วนการลงทุน")
                                elif score > 1:
                                    st.info("💡 **คำแนะนำ:** ข่าวค่อนข้างดี เหมาะกับการเข้าซื้อ")
                                elif score < -3:
                                    st.error("💡 **คำแนะนำ:** ข่าวไม่ดีมาก ควรระมัดระวังหรือพิจารณาขาย")
                                elif score < -1:
                                    st.warning("💡 **คำแนะนำ:** ข่าวค่อนข้างลบ ควรติดตามอย่างใกล้ชิด")
                                else:
                                    st.info("💡 **คำแนะนำ:** ข่าวเป็นกลาง ใช้การวิเคราะห์เทคนิคัลเป็นหลัก")
                                
                            else:
                                st.warning(f"ไม่พบข่าวล่าสุดสำหรับ {selected_stock} หรือไม่สามารถเข้าถึงแหล่งข่าวได้")
                
                with col2:
                    st.write("**💡 ความแตกต่างของการวิเคราะห์:**")
                    st.write("**🆓 แบบฟรี:**")
                    st.write("- วิเคราะห์จากคำศัพท์พื้นฐาน")
                    st.write("- คะแนน -5 ถึง +5")
                    st.write("- ไม่เสียค่าใช้จ่าย")
                    st.write("- ความแม่นยำปานกลาง")
                    
                    st.write("**🤖 แบบ AI:**")
                    st.write("- ใช้ GPT-4o วิเคราะห์ลึก")
                    st.write("- คะแนน -10 ถึง +10")
                    st.write("- เสียค่าใช้จ่าย ~0.2 บาท/ข่าว")
                    st.write("- ความแม่นยำสูง")
            else:
                st.info("ไม่มีหุ้นที่ผ่านเกณฑ์ Win Rate ขั้นต่ำ - ลองปรับลดเกณฑ์ Win Rate เพื่อดูหุ้นเพิ่มเติม")
            
            # Manipulation Risk Analysis
            risk_cols = ['Ticker', 'Close', 'Manipulation_Risk', 'Manipulation_Score', 'Volume_Spikes', 'Price_Reversals', 'WinRate(%)']
            
            if all(col in high_winrate_stocks.columns for col in risk_cols):
                st.markdown("### ⚠️ การวิเคราะห์ความเสี่ยงการปั่น")
                st.dataframe(
                    high_winrate_stocks[risk_cols],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        'Manipulation_Risk': st.column_config.TextColumn('ระดับเสี่ยง', help='ระดับความเสี่ยงการปั่นราคา'),
                        'Manipulation_Score': st.column_config.NumberColumn('คะแนนปั่น', help='คะแนนความเสี่ยงการปั่นราคา (0-100)'),
                        'Volume_Spikes': st.column_config.NumberColumn('ปริมาณพุ่ง', help='จำนวนครั้งที่ปริมาณพุ่งผิดปกติ'),
                        'Price_Reversals': st.column_config.NumberColumn('ราคากลับตัว', help='จำนวนครั้งที่ราคากลับตัวอย่างรวดเร็ว')
                    }
                )
                
                # Summary insights
                high_risk_count = len(high_winrate_stocks[high_winrate_stocks.get('Manipulation_Risk', '') == 'สูง'])
                if high_risk_count > 0:
                    st.warning(f"⚠️ พบ {high_risk_count} หุ้นที่มีความเสี่ยงการปั่นสูง - ควรระวังและติดตามปริมาณการซื้อขายก่อนลงทุน")
                
                best_trend_count = len(high_winrate_stocks[high_winrate_stocks.get('Hold_Recommendation', '') == 'ถือยาว + เทรดสั้น'])
                if best_trend_count > 0:
                    st.success(f"✅ พบ {best_trend_count} หุ้นที่เหมาะสำหรับการถือระยะยาวและเทรดระยะสั้น")
            
            st.markdown("---")
        # Calculate entry and stop loss prices
        high_winrate_stocks = high_winrate_stocks.copy()
        high_winrate_stocks['Entry_Price'] = high_winrate_stocks['Close']
        high_winrate_stocks['Take_Profit'] = round(high_winrate_stocks['Close'] * (1 + tp_percent/100), 2)
        high_winrate_stocks['Stop_Loss'] = round(high_winrate_stocks['Close'] * (1 - sl_percent/100), 2)
        high_winrate_stocks['Potential_Gain'] = round(((high_winrate_stocks['Take_Profit'] - high_winrate_stocks['Close']) / high_winrate_stocks['Close']) * 100, 2)
        high_winrate_stocks['Risk'] = round(((high_winrate_stocks['Close'] - high_winrate_stocks['Stop_Loss']) / high_winrate_stocks['Close']) * 100, 2)
        high_winrate_stocks['Risk_Reward'] = round(high_winrate_stocks['Potential_Gain'] / high_winrate_stocks['Risk'], 2)

        # Add max potential analysis to high winrate stocks
        high_winrate_stocks['Max_Potential(%)'] = high_winrate_stocks['Avg_Max_Gain(%)']
        high_winrate_stocks['Opportunity_Score'] = round(
            (high_winrate_stocks['WinRate(%)'] * 0.6) + 
            (high_winrate_stocks['Max_Potential(%)'] * 0.4), 2
        )
        
        st.markdown("### 📈 ข้อมูลเทคนิคัลและการเทรด")

        # Select relevant columns for display including support/resistance
        display_cols = ['Ticker', 'Open', 'Close', 'EMA9', 'EMA21', 'RSI', 'Entry_Price', 'Take_Profit', 'Stop_Loss', 
                       'WinRate(%)', 'Max_Potential(%)', 'Efficiency(%)', 'Opportunity_Score',
                       'Support', 'Resistance', 'Distance_to_Support(%)', 'Distance_to_Resistance(%)',
                       'Total_Trades', 'Potential_Gain', 'Risk', 'Risk_Reward', 'Best_Strategy']

        high_winrate_display = high_winrate_stocks[display_cols].sort_values('Opportunity_Score', ascending=False)

        # Summary for high win rate stocks
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("จำนวนหุ้น", len(high_winrate_stocks))
        with col2:
            st.metric("Win Rate เฉลี่ย", f"{high_winrate_stocks['WinRate(%)'].mean():.1f}%")
        with col3:
            st.metric("Risk:Reward เฉลี่ย", f"{high_winrate_stocks['Risk_Reward'].mean():.2f}")
        with col4:
            # Telegram Send Button
            if st.button("📱 ส่ง Telegram", type="secondary"):
                with st.spinner("กำลังส่งข้อมูลเข้า Telegram..."):
                    # สร้างรายงานสรุป
                    summary_report = create_summary_report(df_result, st.session_state.get('signals_today', []))
                    
                    # สร้างไฟล์ CSV
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    csv_filename = f"stock_analysis_{timestamp}.csv"
                    
                    # Export ข้อมูลหลัก
                    export_cols = ['Ticker', 'Close', 'WinRate(%)', 'Avg_Max_Gain(%)', 'Best_Strategy', 'Entry_Price', 'Take_Profit', 'Stop_Loss', 'Risk_Reward']
                    
                    # เพิ่มคอลัมน์ที่มีอยู่เท่านั้น
                    available_cols = [col for col in ['Short_Trend', 'Long_Trend', 'Hold_Recommendation', 'Manipulation_Risk'] if col in high_winrate_stocks.columns]
                    export_cols.extend(available_cols)
                    
                    export_df = high_winrate_stocks[export_cols].copy()
                    
                    export_df.to_csv(csv_filename, index=False, encoding='utf-8-sig')
                    
                    # ส่งเข้า Telegram
                    success = send_to_telegram(summary_report, csv_filename)
                    
                    if success:
                        st.success("✅ ส่งข้อมูลเข้า Telegram เรียบร้อยแล้ว!")
                    else:
                        st.error("❌ เกิดข้อผิดพลาดในการส่งข้อมูล")
                    
                    # ลบไฟล์ชั่วคราว
                    try:
                        os.remove(csv_filename)
                    except:
                        pass

        st.dataframe(
            high_winrate_display,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Open": st.column_config.NumberColumn("เปิด", format="%.2f"),
                "Close": st.column_config.NumberColumn("ปิด", format="%.2f"),
                "EMA9": st.column_config.NumberColumn("EMA9", format="%.2f"),
                "EMA21": st.column_config.NumberColumn("EMA21", format="%.2f"),
                "RSI": st.column_config.NumberColumn("RSI", format="%.1f"),
                "Entry_Price": st.column_config.NumberColumn("ราคาเข้า", format="%.2f"),
                "Take_Profit": st.column_config.NumberColumn("เป้าหมาย", format="%.2f"),
                "Stop_Loss": st.column_config.NumberColumn("ตัดขาดทุน", format="%.2f"),
                "Potential_Gain": st.column_config.NumberColumn("กำไรคาด (%)", format="%.2f%%"),
                "Risk": st.column_config.NumberColumn("ความเสี่ยง (%)", format="%.2f%%"),
                "Risk_Reward": st.column_config.NumberColumn("R:R", format="%.2f"),
                "WinRate(%)": st.column_config.NumberColumn("Win Rate", format="%.1f%%"),
                "Max_Potential(%)": st.column_config.NumberColumn("ศักยภาพสูงสุด", format="%.1f%%"),
                "Efficiency(%)": st.column_config.NumberColumn("ประสิทธิภาพ", format="%.1f%%"),
                "Opportunity_Score": st.column_config.NumberColumn("คะแนนโอกาส", format="%.1f"),
                "Support": st.column_config.NumberColumn("แนวรับ", format="%.2f"),
                "Resistance": st.column_config.NumberColumn("แนวต้าน", format="%.2f"),
                "Distance_to_Support(%)": st.column_config.NumberColumn("ระยะแนวรับ", format="%.1f%%"),
                "Distance_to_Resistance(%)": st.column_config.NumberColumn("ระยะแนวต้าน", format="%.1f%%"),
            }
        )

        # Best opportunities
        if len(high_winrate_stocks) > 0:
            best_stock = high_winrate_stocks.loc[high_winrate_stocks['Opportunity_Score'].idxmax()]
            st.success(f"""
            **🌟 หุ้นที่น่าสนใจที่สุด: {best_stock['Ticker']}**
            
            **📊 ข้อมูลพื้นฐาน:**
            - ราคาปัจจุบัน: {best_stock['Close']} บาท
            - แนวรับ: {best_stock['Support']} บาท (ระยะ: {best_stock['Distance_to_Support(%)']}%)
            - แนวต้าน: {best_stock['Resistance']} บาท (ระยะ: {best_stock['Distance_to_Resistance(%)']}%)
            
            **💰 ผลตอบแทนที่สมจริง (หลังหักค่าใช้จ่าย):**
            - Win Rate: {best_stock['WinRate(%)']}%
            - ศักยภาพสูงสุด: {best_stock['Max_Potential(%)']}% (หลังหักค่าธรรมเนียม 0.3%)
            - ประสิทธิภาพ: {best_stock['Efficiency(%)']}%
            - เป้าหมาย: {best_stock['Take_Profit']} บาท (+{best_stock['Potential_Gain']}%)
            - ตัดขาดทุน: {best_stock['Stop_Loss']} บาท (-{best_stock['Risk']}%)
            
            **⚠️ ความเสี่ยงที่ควรรู้:**
            - ค่าใช้จ่ายรวม: ~0.3% ต่อการเทรด
            - ระดับความเสี่ยง: {best_stock['Risk']}%
            - อัตราส่วนกำไร:ขาดทุน = 1:{best_stock['Risk']/best_stock['Potential_Gain'] if best_stock['Potential_Gain'] > 0 else 0:.1f}
            
            **🎯 กลยุทธ์ที่แนะนำ:**
            - {best_stock['Best_Strategy']}
            - คะแนนโอกาส: {best_stock['Opportunity_Score']}
            
            **💡 คำแนะนำสำหรับมือใหม่:**
            - เริ่มต้นด้วยจำนวนเงินที่สูญเสียได้
            - ใช้ Stop Loss ทุกครั้ง
            - ไม่ควรเทรดเกิน 2-3% ของเงินทุนต่อคำสั่ง
            
            **🌟 เฉพาะ Gold & Forex:**
            - ทองคำ: ได้รับผลกระทบจากดอลลาร์และภาวะเศรษฐกิจ
            - สกุลเงิน: เทรดได้ 24 ชั่วโมง แต่ระวัง Swap Rate
            - ใช้ Leverage ต่ำ (1:10 หรือต่ำกว่า) สำหรับมือใหม่
            """)
    else:
        st.info(f"ไม่มีหุ้นที่มี Win Rate สูงกว่า {min_winrate}% ในช่วงนี้")

        # Show alternative suggestions based on available data
        if len(df_result) > 0:
            max_available_winrate = df_result['WinRate(%)'].max()
            stocks_above_60 = df_result[df_result['WinRate(%)'] > 60]

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Win Rate สูงสุด", f"{max_available_winrate:.1f}%")
            with col2:
                st.metric("หุ้น Win Rate > 60%", len(stocks_above_60))

        st.markdown("**คำแนะนำ:**")
        st.markdown("- ลองลด Min Win Rate ในแถบด้านซ้าย")
        st.markdown("- ปรับ Take Profit หรือ Stop Loss")
        st.markdown("- เปลี่ยน timeframe หรือ period")
        
        # Add realistic profit calculation example
        st.info("""
        **💡 ตัวอย่างการคำนวณกำไรจริง:**
        
        สมมติซื้อหุ้น ABC ที่ราคา 100 บาท จำนวน 1,000 หุ้น (มูลค่า 100,000 บาท)
        
        **ค่าใช้จ่ายเมื่อซื้อ:**
        - ค่าธรรมเนียม: 100,000 × 0.157% = 157 บาท
        - ค่าสเปรด: 100,000 × 0.1% = 100 บาท  
        - ค่าสลิปเพจ: 100,000 × 0.05% = 50 บาท
        - รวม: 307 บาท
        
        **เมื่อขาย (สมมติกำไร 5%):**
        - ราคาขาย: 105 บาท/หุ้น
        - มูลค่าขาย: 105,000 บาท
        - ค่าใช้จ่ายเมื่อขาย: 105,000 × 0.307% = 322 บาท
        
        **กำไรสุทธิ:**
        - กำไรก่อนหักค่าใช้จ่าย: 5,000 บาท
        - หักค่าใช้จ่ายรวม: 629 บาท
        - กำไรสุทธิ: 4,371 บาท (4.37%)
        
        **สรุป:** กำไรจริงต่ำกว่าที่คิด เพราะต้องหักค่าใช้จ่าย!
        """)

    # Current Signals
    st.header("🎯 สัญญาณซื้อวันนี้")

    if st.session_state.signals_today:
        df_signals = pd.DataFrame(st.session_state.signals_today)
        df_signals['Date'] = pd.to_datetime(df_signals['Date']).dt.tz_localize(None)

        # Add header with Telegram button
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            st.write(f"**{len(df_signals)} สัญญาณพบ**")
        with col3:
            if st.button("📱 ส่งสัญญาณ Telegram", type="secondary", key="signals_telegram"):
                with st.spinner("กำลังส่งสัญญาณเข้า Telegram..."):
                    # สร้างรายงานสัญญาณ
                    signals_report = f"""
🔔 <b>สัญญาณการซื้อวันนี้</b>
📅 <b>วันที่:</b> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

📊 <b>พบสัญญาณทั้งหมด:</b> {len(st.session_state.signals_today)} รายการ

🎯 <b>สัญญาณแนะนำ (Top 10):</b>
"""
                    
                    # เรียงลำดับตาม Risk:Reward
                    sorted_signals = sorted(st.session_state.signals_today, key=lambda x: x.get('Risk_Reward', 0), reverse=True)
                    
                    for i, signal in enumerate(sorted_signals[:10], 1):
                        signals_report += f"""
{i}. {signal['Ticker']} - {signal['Strategy']}
   ราคา: {signal['Current_Price']} | เป้าหมาย: {signal.get('Target_TP', 'N/A')} | Stop: {signal.get('Initial_Stop', 'N/A')}
   R:R = {signal.get('Risk_Reward', 'N/A')} | RSI: {signal.get('RSI', 'N/A')}
"""
                    
                    # ส่งเข้า Telegram
                    success = send_to_telegram(signals_report)
                    
                    if success:
                        st.success("✅ ส่งสัญญาณเข้า Telegram เรียบร้อยแล้ว!")
                    else:
                        st.error("❌ เกิดข้อผิดพลาดในการส่งสัญญาณ")

        # Chart Selection
        st.subheader("📊 กราฟแบบ Interactive")
        
        # Create selectbox for chart selection
        available_tickers = df_signals['Ticker'].unique().tolist()
        
        col_chart1, col_chart2 = st.columns([1, 1])
        with col_chart1:
            selected_ticker_chart = st.selectbox(
                "🎯 เลือกหุ้นที่ต้องการดูกราฟ:",
                options=available_tickers,
                key="ticker_chart_select"
            )
        
        with col_chart2:
            if st.button("📈 แสดงกราฟ", type="primary", key="show_chart"):
                st.session_state.show_chart_for = selected_ticker_chart
        
        # Show chart if ticker is selected
        if hasattr(st.session_state, 'show_chart_for') and st.session_state.show_chart_for:
            with st.spinner(f"กำลังสร้างกราฟสำหรับ {st.session_state.show_chart_for}..."):
                try:
                    # Get stock data for the selected ticker
                    ticker_info = st.session_state.show_chart_for
                    
                    # Get historical data from stored data or fetch fresh data
                    if hasattr(st.session_state, 'stock_data_cache') and ticker_info in st.session_state.stock_data_cache:
                        df_stock = st.session_state.stock_data_cache[ticker_info]
                    else:
                        # Fetch fresh data using current settings
                        df_stock = get_stock_data(ticker_info, period, timeframe)
                        if df_stock is not None:
                            df_stock = calculate_indicators(df_stock, timeframe)
                            df_stock = add_strategy_signals(df_stock, timeframe)
                    
                    if df_stock is not None and not df_stock.empty:
                        # Get related signal info
                        ticker_signals = df_signals[df_signals['Ticker'] == ticker_info]
                        if not ticker_signals.empty:
                            best_strategy = ticker_signals.iloc[0]['Strategy']
                            support_level = ticker_signals.iloc[0].get('Support', None)
                            resistance_level = ticker_signals.iloc[0].get('Resistance', None)
                        else:
                            best_strategy = "ไม่ระบุ"
                            support_level = None
                            resistance_level = None
                        
                        # Create and display chart
                        chart_fig = create_stock_chart(
                            ticker_info, 
                            df_stock, 
                            support_level, 
                            resistance_level, 
                            best_strategy, 
                            st.session_state.signals_today
                        )
                        
                        if chart_fig:
                            st.plotly_chart(chart_fig, use_container_width=True)
                            
                            # Display additional chart info
                            col_info1, col_info2, col_info3 = st.columns(3)
                            with col_info1:
                                st.info(f"**หุ้น:** {ticker_info}")
                            with col_info2:
                                st.info(f"**กลยุทธ์แนะนำ:** {best_strategy}")
                            with col_info3:
                                if ticker_signals is not None and not ticker_signals.empty:
                                    current_price = ticker_signals.iloc[0]['Current_Price']
                                    st.info(f"**ราคาปัจจุบัน:** {current_price:.2f}")
                            
                            # Chart explanation
                            with st.expander("📖 คำอธิบายกราฟ"):
                                st.markdown("""
                                **สัญลักษณ์ในกราฟ:**
                                - 🕯️ **เทียนแดง/เขียว**: ราคาเปิด-ปิด-สูง-ต่ำ
                                - 📈 **เส้นสีส้ม**: EMA9 (Moving Average 9 วัน)
                                - 📈 **เส้นสีน้ำเงิน**: EMA21 (Moving Average 21 วัน)
                                - 🟢 **เส้นประ**: แนวรับ (Support Level)
                                - 🔴 **เส้นประ**: แนวต้าน (Resistance Level)
                                - ⭐ **ดาวสีเขียว**: จุดเข้าแนะนำ
                                - 🎯 **เส้นประ Take Profit**: เป้าหมายขาย
                                - 🛑 **เส้นประ Stop Loss**: ตัดขาดทุน
                                - 🔺 **สามเหลี่ยม**: จุดสัญญาณจากกลยุทธ์ต่างๆ
                                
                                **วิธีใช้กราฟ:**
                                - คลิกขยายได้ และเลื่อนดูย้อนหลังได้
                                - วางเมาส์เพื่อดูข้อมูลในแต่ละจุด
                                - ใช้เปรียบเทียบระหว่างกลยุทธ์
                                """)
                        else:
                            st.error("ไม่สามารถสร้างกราฟได้")
                    else:
                        st.error(f"ไม่สามารถดึงข้อมูลสำหรับ {ticker_info} ได้")
                except Exception as e:
                    st.error(f"เกิดข้อผิดพลาดในการแสดงกราฟ: {str(e)}")
                    
        st.markdown("---")

        # Display entry and risk management first
        st.subheader("💰 ราคาเข้าและการจัดการความเสี่ยง")
        entry_cols = ['Ticker', 'Strategy', 'Current_Price', 'Suggested_Entry', 
                     'Initial_Stop', 'Trailing_Stop', 'Target_TP', 'Risk_Reward']
        
        if all(col in df_signals.columns for col in entry_cols):
            st.dataframe(
                df_signals[entry_cols], 
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Current_Price": st.column_config.NumberColumn("ราคาปัจจุบัน", format="%.2f"),
                    "Suggested_Entry": st.column_config.NumberColumn("ราคาเข้าแนะนำ", format="%.2f"),
                    "Initial_Stop": st.column_config.NumberColumn("Stop Loss เริ่มต้น", format="%.2f"),
                    "Trailing_Stop": st.column_config.NumberColumn("Trailing Stop", format="%.2f"),
                    "Target_TP": st.column_config.NumberColumn("เป้าหมาย TP", format="%.2f"),
                    "Risk_Reward": st.column_config.NumberColumn("Risk:Reward", format="%.2f"),
                }
            )
            
            st.info("""
            💡 **คำอธิบายกลยุทธ์การเทรดแบบง่าย ๆ:**
            
            **🔄 กลยุทธ์การกลับตัว (Strategy 1,5)** - เหมาะกับคนชอบซื้อหุ้นที่ลดลงแล้ว
            • ซื้อเมื่อหุ้นลดลงมากแล้ว (oversold) แต่เริ่มมีสัญญาณกลับขึ้น
            • เหมือนซื้อของลดราคา - รอให้ราคาลง แล้วค่อยซื้อ
            • เข้าต่ำกว่าราคาปัจจุบัน 0.5% (ใส่ order รอ)
            
            **📈 กลยุทธ์โมเมนตัม (Strategy 2,4)** - เหมาะกับคนชอบตามเทรนด์
            • ซื้อเมื่อหุ้นมีแนวโน้มขึ้น และมีแรงซื้อดี
            • เหมือนขึ้นรถไฟที่กำลังเร่งความเร็ว
            • เข้าสูงกว่าราคาปัจจุบัน 0.2% (ตามโมเมนตัม)
            
            **💥 กลยุทธ์ Breakout (Strategy 3,6)** - เหมาะกับคนชอบจับจังหวะ
            • ซื้อเมื่อหุ้นทะลุแนวต้าน หรือมีปริมาณการซื้อขายสูงผิดปกติ
            • เหมือนประตูที่ถูกเปิดออก - ราคาจะวิ่งขึ้นได้
            • เข้าเหนือแนวต้าน 0.5% (ยืนยันการทะลุ)
            
            **🏦 กลยุทธ์การเงินสถาบัน (Strategy 7) ใหม่!** - ตามรอยเงินสถาบัน
            • ซื้อเมื่อมีการไหลเข้าของเงินขนาดใหญ่ (VPT + MFI แข็งแกร่ง)
            • จับสัญญาณการสะสมของกองทุน และนักลงทุนสถาบัน
            • เข้าตามกระแสเงินสถาบัน พร้อม EMA ที่เรียงตัวดี
            
            **💨 กลยุทธ์ความผันผวน (Strategy 8) ใหม่!** - จับวงจรความผันผวน
            • ซื้อเมื่อความผันผวนต่ำ (BB Squeeze) แล้วเริ่มขยายตัว
            • ตรวจจับการบีบตัวของ Bollinger Bands และปริมาณที่เพิ่มขึ้น
            • เข้าก่อนการระเบิดของความผันผวน - ศักยภาพกำไรสูง
            
            **💰 การคำนวณกำไร-ขาดทุนที่สมจริง:**
            • **หุ้นไทย**: ค่าธรรมเนียม 0.157% + สเปรด 0.1% + สลิปเพจ 0.05% = ~0.3%
            • **Gold/Forex**: สเปรด 0.1-0.2% + สลิปเพจ 0.05% = ~0.15-0.25%
            • **หุ้นสหรัฐ**: ค่าธรรมเนียม $0-7 + สเปรด 0.05% + สลิปเพจ 0.05% = ~0.1-0.2%
            • **สกุลเงิน**: สเปรดต่ำสุด แต่ต้องระวัง Swap Rate สำหรับ Overnight
            
            **📊 ตัวชี้วัดสำคัญ:**
            • **EMA9/EMA21**: เส้นเฉลี่ยระยะสั้น/กลาง (แนวโน้มราคา)
            • **RSI**: วัดว่าหุ้นถูกซื้อ/ขายมากไป (0-100)
            • **MACD**: วัดความแรงของเทรนด์
            • **ปริมาณ/เฉลี่ย**: เทียบปริมาณวันนี้กับปกติ
            • **แนวรับ/ต้าน**: ระดับราคาที่หุ้นมักกลับตัว
            """)

        # Group by strategy with enhanced display
        st.subheader("📋 รายละเอียดสัญญาณแต่ละกลยุทธ์")
        for strategy in ['Strat1', 'Strat2', 'Strat3', 'Strat4', 'Strat5', 'Strat6', 'Strat7', 'Strat8']:
            strategy_signals = df_signals[df_signals['Strategy'] == strategy]
            if not strategy_signals.empty:
                strategy_names = {
                    'Strat1': 'กลยุทธ์ที่ 1: Multi-Oscillator Reversal (เหมาะกับผู้ลงทุนอนุรักษ์)',
                    'Strat2': 'กลยุทธ์ที่ 2: MACD + Multi-Momentum (เหมาะกับตามเทรนด์)', 
                    'Strat3': 'กลยุทธ์ที่ 3: Bollinger Bands + Channel Breakout (เหมาะกับผู้ชำนาญ)',
                    'Strat4': 'กลยุทธ์ที่ 4: Multi-Timeframe Momentum (เหมาะกับผู้ปฏิบัติการ)',
                    'Strat5': 'กลยุทธ์ที่ 5: Advanced Mean Reversion (เหมาะกับผู้อดทน)',
                    'Strat6': 'กลยุทธ์ที่ 6: Multi-Confirmation Breakout (เหมาะกับผู้กล้าเสี่ยง)',
                    'Strat7': 'กลยุทธ์ที่ 7: Institutional Money Flow ใหม่! (จับการสะสมของสถาบัน)',
                    'Strat8': 'กลยุทธ์ที่ 8: Volatility Expansion ใหม่! (จับการขยายตัวของความผันผวน)'
                }
                st.write(f"**{strategy_names[strategy]}** ({len(strategy_signals)} สัญญาณ)")
                
                # Show detailed columns for each strategy
                detail_cols = ['Ticker', 'Current_Price', 'Suggested_Entry', 'EMA9', 'EMA21', 'RSI', 'MACD_diff', 
                              'Volume_ratio', 'BB_position', 'Support', 'Resistance', 'Distance_to_Support(%)', 'Distance_to_Resistance(%)',
                              'Abnormal_Buy_Pressure', 'Abnormal_Sell_Pressure']
                
                available_cols = [col for col in detail_cols if col in strategy_signals.columns]
                st.dataframe(
                    strategy_signals[available_cols],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "Current_Price": st.column_config.NumberColumn("ราคาปัจจุบัน", format="%.2f"),
                        "Suggested_Entry": st.column_config.NumberColumn("ราคาเข้าแนะนำ", format="%.2f"),
                        "EMA9": st.column_config.NumberColumn("EMA9", format="%.2f"),
                        "EMA21": st.column_config.NumberColumn("EMA21", format="%.2f"),
                        "RSI": st.column_config.NumberColumn("RSI", format="%.1f"),
                        "MACD_diff": st.column_config.NumberColumn("MACD", format="%.4f"),
                        "Volume_ratio": st.column_config.NumberColumn("ปริมาณ/เฉลี่ย", format="%.2f"),
                        "BB_position": st.column_config.NumberColumn("ตำแหน่ง BB", format="%.3f"),
                        "Support": st.column_config.NumberColumn("แนวรับ", format="%.2f"),
                        "Resistance": st.column_config.NumberColumn("แนวต้าน", format="%.2f"),
                        "Distance_to_Support(%)": st.column_config.NumberColumn("ระยะแนวรับ", format="%.1f%%"),
                        "Distance_to_Resistance(%)": st.column_config.NumberColumn("ระยะแนวต้าน", format="%.1f%%"),
                        "Abnormal_Buy_Pressure": st.column_config.CheckboxColumn("แรงซื้อผิดปกติ"),
                        "Abnormal_Sell_Pressure": st.column_config.CheckboxColumn("แรงขายผิดปกติ"),
                    }
                )
    else:
        st.info("No trading signals found for the current period.")

    # Export functionality
    st.header("📥 Export Results")

    col1, col2 = st.columns(2)

    with col1:
        # Create Excel file in memory
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_result.to_excel(writer, sheet_name="Backtest", index=False)
            if st.session_state.signals_today:
                df_signals = pd.DataFrame(st.session_state.signals_today)
                df_signals['Date'] = pd.to_datetime(df_signals['Date']).dt.tz_localize(None)
                df_signals.to_excel(writer, sheet_name="Signals", index=False)
            else:
                # Create empty signals sheet
                empty_signals = pd.DataFrame(columns=["Ticker", "Date", "Strategy", "Open", "Close", "EMA9", "EMA21", "RSI", "MACD_diff", "Volume", "BB_position", "Volume_ratio"])
                empty_signals.to_excel(writer, sheet_name="Signals", index=False)

        excel_data = output.getvalue()

        st.download_button(
            label="📊 Download Excel Report",
            data=excel_data,
            file_name=f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    with col2:
        # CSV export for backtest results
        csv_data = df_result.to_csv(index=False)
        st.download_button(
            label="📄 Download CSV (Backtest)",
            data=csv_data,
            file_name=f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

# Footer
st.markdown("---")
st.markdown("""
**⚠️ ข้อควรระวัง:**
- เครื่องมือนี้เพื่อการศึกษาและวิจัยเท่านั้น
- ผลการดำเนินงานในอดีตไม่ได้รับประกันผลในอนาคต
- กำไรที่แสดงเป็นการคำนวณที่รวมค่าใช้จ่ายจริง (ค่าธรรมเนียม 0.157% + สเปรด 0.1% + สลิปเพจ 0.05%)
- ศึกษาข้อมูลและประเมินความเสี่ยงด้วยตนเองก่อนลงทุน

**💡 หลักการจัดการเงินพื้นฐาน:**
- ใช้เงินที่เสียแล้วไม่กระทบชีวิต
- เทรดไม่เกิน 2-3% ของเงินทุนต่อคำสั่ง
- ตั้ง Stop Loss ทุกครั้ง
- กระจายความเสี่ยงในหลายหุ้น
- หยุดเทรดเมื่อขาดทุนติดต่อกัน
""")
