import streamlit as st
from PIL import Image
import google.generativeai as genai
import sqlite3
from datetime import datetime
import pandas as pd
import io

# --- 1. НАСТРОЙКА ИИ (GEMINI) ---
# Получи бесплатный ключ здесь: https://google.com
GOOGLE_API_KEY = "ВСТАВЬ_СВОЙ_КЛЮЧ_ЗДЕСЬ"
genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

# --- 2. ДИЗАЙН ---
st.set_page_config(page_title="FoodScan Ultra-Vision", layout="centered")
st.markdown("""
    <style>
    .stApp { background-color: #0E1117; }
    .stButton>button { width: 100%; border-radius: 20px; background: #FF4B4B; color: white; font-weight: bold; }
    .reportview-container .main .block-container { padding-top: 1rem; }
    </style>
    """, unsafe_allow_html=True)

# --- 3. БД ---
conn = sqlite3.connect('food_ultra_v14.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute(
    'CREATE TABLE IF NOT EXISTS logs (date TEXT, food TEXT, cal INTEGER, protein REAL, fat REAL, carbs REAL)')
conn.commit()

# --- 4. ИНТЕРФЕЙС ---
st.title("🛡️ FoodScan Ultra-Vision")
st.caption("Самый точный анализ состава еды с помощью нейронных сетей нового поколения")

tab1, tab2 = st.tabs(["🔍 Точный Сканер", "📊 История и Анализ"])

with tab1:
    img_file = st.file_uploader("Загрузите фото тарелки", type=["jpg", "png", "jpeg", "heic"])

    if img_file:
        img = Image.open(img_file)
        st.image(img, use_container_width=True)

        if st.button("🚀 ПРОВЕСТИ ГЛУБОКИЙ АНАЛИЗ"):
            with st.spinner('ИИ распознает ингредиенты и оценивает вес...'):
                # Формируем запрос для ИИ
                prompt = """
                Проанализируй это фото еды. 
                1. Перечисли все ингредиенты.
                2. Оцени примерный вес каждого в граммах.
                3. Рассчитай КБЖУ (Калории, Белки, Жиры, Углеводы) для всего блюда.
                Выдай ответ строго в формате:
                Продукты: <список через запятую>
                Калории: <число>
                Белки: <число>
                Жиры: <число>
                Углеводы: <число>
                Краткое обоснование: <1 предложение>
                """

                # Отправляем фото в Gemini
                response = model.generate_content([prompt, img])
                text = response.text

                # Парсим ответ (упрощенно)
                try:
                    res_data = {}
                    for line in text.split('\n'):
                        if ':' in line:
                            key, val = line.split(':', 1)
                            res_data[key.strip()] = val.strip()

                    st.success("Анализ завершен!")

                    # Вывод результатов
                    col1, col2, col3, col4 = st.columns(4)
                    cal = int(''.join(filter(str.isdigit, res_data.get('Калории', '0'))))
                    p = float(''.join(c for c in res_data.get('Белки', '0') if c.isdigit() or c == '.'))
                    f = float(''.join(c for c in res_data.get('Жиры', '0') if c.isdigit() or c == '.'))
                    c = float(''.join(c for c in res_data.get('Углеводы', '0') if c.isdigit() or c == '.'))

                    col1.metric("Ккал", cal)
                    col2.metric("Белки", f"{p}г")
                    col3.metric("Жиры", f"{f}г")
                    col4.metric("Углев", f"{c}г")

                    st.write(f"**Состав:** {res_data.get('Продукты', 'Не определено')}")
                    st.write(f"**Почему так:** {res_data.get('Краткое обоснование', '')}")

                    if st.button("📥 СОХРАНИТЬ РЕЗУЛЬТАТ"):
                        now = datetime.now().strftime("%Y-%m-%d %H:%M")
                        cursor.execute("INSERT INTO logs VALUES (?,?,?,?,?,?)",
                                       (now, res_data.get('Продукты', 'Еда'), cal, p, f, c))
                        conn.commit()
                        st.balloons()
                except Exception as e:
                    st.error(f"Не удалось распознать формат ответа. ИИ сказал: {text}")

with tab2:
    df = pd.read_sql_query("SELECT * FROM logs ORDER BY date DESC", conn)
    if not df.empty:
        st.dataframe(df, use_container_width=True)
    else:
        st.info("История пуста")
