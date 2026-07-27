import base64
import json
import os
import random

from google import genai
from google.genai import types
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="パラレルワールド寄せ書き",
    page_icon="📜",
    layout="wide",
)

st.title("📜 パラレルワールド寄せ書きアプリ")
st.caption(
    "パラレルワールドのあなたへ、10人の仲間たちから寄せ書きが届きます。"
)

# APIキーの設定
api_key = None
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.environ.get("GEMINI_API_KEY")

if not api_key:
    st.error(
        "APIキーが設定されていません。\n\n"
        "・Streamlit Secrets: `.streamlit/secrets.toml` に `GEMINI_API_KEY` を記述\n"
        '・環境変数: `export GEMINI_API_KEY="あなたのキー"` を設定'
    )
    st.stop()

# Gemini
client = genai.Client(api_key=api_key)
MODEL_CANDIDATES = [
    "gemini-3.5-flash",
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]


# Base64文字列に変換
def get_base64_image(image_path):
    if os.path.exists(image_path):
        with open(image_path, "rb") as img_file:
            encoded = base64.b64encode(img_file.read()).decode()
            return f"data:image/png;base64,{encoded}"
    return ""


# 属性ごと「成し遂げたこと」
ACHIEVEMENT_DEFAULTS = {
    "幼稚園児": "砂遊びで、巨大お城をつくった。",
    "小学生": "あさがおを１週間咲かせ続けた。",
    "中学生": "クラスリレーのアンカーで１位でゴールした。",
    "高校生": "陸上部の応援歌を作詞した。",
    "書道サークル": "県で金賞受賞した。",
    "大人手品クラブ": "１０羽の鳩マジックを成功させた。",
    "じゃんけん必勝法セミナー": "チョキで３０連勝した。",
    "その他（自由入力）": "大食いチャレンジ成功し、１万円GETした。",
}


# 属性更新
def on_group_change():
    selected = st.session_state["selected_group_key"]
    if selected in ACHIEVEMENT_DEFAULTS:
        st.session_state["achievement_input"] = ACHIEVEMENT_DEFAULTS[selected]


# セッション初期化
if "achievement_input" not in st.session_state:
    st.session_state["achievement_input"] = ACHIEVEMENT_DEFAULTS["幼稚園児"]



# サイドバー
with st.sidebar:
    st.header("⚙️ シチュエーション設定")

    user_name = st.text_input("あなたの名前", value="佐々木")

    # 敬称選択
    honorific_options = [
        "さん",
        "ちゃん",
        "くん",
        "氏",
        "なし",
        "その他（自由入力）",
    ]
    selected_honorific = st.selectbox("敬称", honorific_options, index=0)

    if selected_honorific == "その他（自由入力）":
        custom_honorific = st.text_input("敬称を入力", value="様")
        display_name = f"{user_name}{custom_honorific}"
    elif selected_honorific == "なし":
        display_name = user_name
    else:
        display_name = f"{user_name}{selected_honorific}"
   

    # 状況・イベント選択
    event_type = st.selectbox(
        "状況・イベント",
        [
            "別れ（転校・退職・移動・卒業など）",
            "誕生日",
            "表彰・達成のお祝い",
            "その他（自由入力）",
        ],
    )

    if event_type == "その他（自由入力）":
        event_name = st.text_input(
            "具体的な状況を入力", value="世界一周の旅へ出発"
        )
    else:
        event_name = event_type

    # 中央一言メッセージ
    if "別れ" in event_type:
        main_word = "今までありがとう！"
    elif "誕生日" in event_type:
        main_word = "お誕生日おめでとう！"
    elif "表彰" in event_type or "達成" in event_type:
        main_word = "おめでとう！"
    else:
        main_word = f"{event_name}おめでとう！"

    # 属性の選択
    group_options = list(ACHIEVEMENT_DEFAULTS.keys())

    selected_group = st.selectbox(
        "あなたの属性・所属",
        group_options,
        key="selected_group_key",
        on_change=on_group_change,
    )

    if selected_group == "その他（自由入力）":
        group_name = st.text_input(
            "具体的な属性・所属を入力", value="魔法使い養成学校"
        )
    else:
        group_name = selected_group

    character = st.text_input("あなたのキャラクター", value="愉快")

    # 成し遂げたことエリア
    achievement = st.text_input(
        "成し遂げたこと", key="achievement_input"
    )

    st.markdown(
        """
    <style>
    div.stButton > button {
        background-color: #649272; /* 背景色（緑） */
        color: white;             /* 文字色 */
        border-radius: 8px;        /* 角丸 */
        border: none;
    }
    div.stButton > button:hover {
        background-color: #4A6C54; /* ホバー時の色 */
        color: white;
    }
    </style>
    """,
        unsafe_allow_html=True,
    )
    generate_btn = st.button("✨ 寄せ書きを届けてもらう", type="primary")

# メッセージ生成
if generate_btn:
    with st.spinner("パラレルワールドの仲間たちがメッセージを書いています..."):
        prompt = f"""
あなたはパラレルワールドの仲間たちの代弁者です。
以下のシチュエーションに基づき、主人公「{display_name}」に対する10人からの寄せ書きメッセージを作成してください。

【シチュエーション】
- 送り主たちの集まり・属性: {group_name}
- 主人公の名前: {display_name}
- 主人公のキャラクター: {character}
- 主人公が成し遂げたこと: {achievement}
- 状況: {event_name}

【要求事項】
- それぞれ立場の異なる10人の仲間（関係者）からの、個性豊かで温かい（またはクスッと笑える）メッセージ（各40文字程度）を作成してください。
- 各メッセージには「差出人の名前や立場（例: ライバルの佐々木、隣の席のマイ、講師の山本など）」を含めてください。
- 本文「('text')」には、差出人の名前は含めないでください。
- 「{group_name}」ならではの口調やトーン、および主人公のキャラクター「{character}」、「{achievement}」のエピソードをしっかりと反映させてください。
"""

        response = None
        last_error = None

        for model_name in MODEL_CANDIDATES:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema={
                            "type": "OBJECT",
                            "properties": {
                                "messages": {
                                    "type": "ARRAY",
                                    "items": {
                                        "type": "OBJECT",
                                        "properties": {
                                            "sender": {"type": "STRING"},
                                            "text": {"type": "STRING"},
                                        },
                                        "required": ["sender", "text"],
                                    },
                                }
                            },
                            "required": ["messages"],
                        },
                    ),
                )
                if response and response.text:
                    break
            except Exception as e:
                last_error = e
                continue

        if response and response.text:
            try:
                data = json.loads(response.text)
                st.session_state["yosegaki_data"] = data.get("messages", [])
                st.session_state["current_info"] = {
                    "name": display_name,  
                    "d_name": user_name,
                    "group": group_name,
                    "event": event_name,
                    "main_word": main_word,
                }
            except Exception as e:
                st.error(f"データの解析に失敗しました: {e}")
        else:
            st.error(
                "現在サーバーが混雑しています。少し時間をおいて再度お試しください。\n"
                f"（詳細: {last_error}）"
            )

# メッセージの表示
if "yosegaki_data" in st.session_state and st.session_state["yosegaki_data"]:
    info = st.session_state["current_info"]
    messages = st.session_state["yosegaki_data"]

    st.subheader(f"🌺 {info['group']} のみんなから届いた色紙")

    # Base64形式で取得
    haikei_bg_url = get_base64_image("s_haikei.png")

    # 中央タイトルカード
    center_html = f"""<div class="center-title-card">
<div class="center-main-word"> {info['main_word']}</div>
<div class="center-user-name">{info['name']}</div>
</div>"""

    # メッセージカードグリッド
    positions = [
        (1, 1),
        (1, 2),
        (1, 3),
        (1, 4),
        (2, 1),
        (2, 4),
        (3, 1),
        (3, 2),
        (3, 3),
        (3, 4),
    ]

    # 6種類の手書きフォント
    font_classes = [
        "handwriting-0",
        "handwriting-1",
        "handwriting-2",
        "handwriting-3",
        "handwriting-4",
        "handwriting-5",
    ]
    assigned_fonts = font_classes + random.sample(font_classes, 4)
    random.shuffle(assigned_fonts)

    cards_html = ""
    for idx, msg in enumerate(messages[:10]):
        row, col = positions[idx]
        font_cls = assigned_fonts[idx]

        cards_html += f"""<div class="yosegaki-card {font_cls}" style="grid-row: {row}; grid-column: {col};">
<div class="yosegaki-text">{msg.get('text')}</div>
<div class="yosegaki-sender"> {msg.get('sender')}</div>
</div>"""

    # HTMLコンテナ JavaScript
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <!-- 6種類の手書き風フォントを一括読み込み -->
        <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Kiwi+Maru:wght@400;500&family=Klee+One:wght@400;600&family=Potta+One&family=Yomogi&family=Yuji+Syuku&family=Zen+Kurenaido&display=swap">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
        <style>
            body {{
                margin: 0;
                padding: 10px;
                background-color: transparent;
            }}
            .download-btn {{
                background-color: #649272;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 8px;
                font-size: 1rem;
                font-weight: bold;
                cursor: pointer;
                margin-bottom: 16px;
                margin-top: 20px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                transition: background-color 0.2s;
            }}
            .download-btn:hover {{
                background-color: #4A6C54;
            }}
            .shikishi-board {{
                background-repeat: repeat;
                background-size: 850px 600px;
                background-image:linear-gradient(rgba(253, 246, 238, 0.7), rgba(253, 246, 238, 0.7)),url('{haikei_bg_url}');
                border: 5px solid #FFD700;
                border-radius: 5px;
                padding: 24px;
                box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15);
            }}
            .shikishi-grid {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                grid-template-rows: repeat(3, auto);
                gap: 16px;
            }}
            .center-title-card {{
                grid-column: 2 / 4;
                grid-row: 2;
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;
                text-align: center;
                padding: 20px;
                z-index: 2;
                min-height: 150px;
                font-family: 'Zen Kurenaido', sans-serif;
            }}
            .center-main-word {{
                font-size: 2.0rem;
                font-weight: bold;
                color: #e76f51;
                margin-bottom: 8px;
                line-height: 1.2;
            }}
            .center-user-name {{
                font-size: 2.5rem;
                font-weight: bold;
                color: #1d3557;
                border-bottom: 3px solid #e76f51;
                padding-bottom: 4px;
            }}
            .yosegaki-card {{
                background-color: #ffffff;
                padding: 12px;
                box-shadow: 2px 3px 6px rgba(0, 0, 0, 0.1);
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                min-height: 135px;
                box-sizing: border-box;
            }}
            .yosegaki-text {{
                font-size: 1.05rem;
                color: #2b2b2b;
                line-height: 1.5;
                white-space: pre-wrap;
                margin-bottom: 8px;
            }}
            .yosegaki-sender {{
                font-size: 0.95rem;
                font-weight: bold;
                color: #1d3557;
                text-align: right;
                border-top: 1px dashed #e9c46a;
                padding-top: 4px;
            }}

            /*6つの手書き風フォント*/
            .handwriting-0 {{ font-family: 'Zen Kurenaido', sans-serif; }}
            .handwriting-1 {{ font-family: 'Yomogi', cursive; }}
            .handwriting-2 {{ font-family: 'Klee One', cursive; }}
            .handwriting-3 {{ font-family: 'Kiwi Maru', serif; }}
            .handwriting-4 {{ font-family: 'Yuji Syuku', serif; }}
            .handwriting-5 {{ font-family: 'Potta One', display; }}
            .handwriting-5 .yosegaki-text {{
                font-size: 0.88rem;
                line-height: 1.3;
            }}
        </style>
    </head>
    <body>
        <div class="shikishi-board" id="shikishi-target">
            <div class="shikishi-grid">
                {center_html}
                {cards_html}
            </div>
        </div>
        <button class="download-btn" onclick="downloadShikishi()">色紙を画像（PNG）として保存</button>

        <script>
        function downloadShikishi() {{
            const target = document.getElementById("shikishi-target");
            html2canvas(target, {{
                scale: 2,
                useCORS: true,
                backgroundColor: "#fcf8ee"
            }}).then(canvas => {{
                const link = document.createElement("a");
                link.download = "{info['d_name']}様寄せ書き色紙.png";
                link.href = canvas.toDataURL("image/png");
                link.click();
            }}).catch(err => {{
                alert("画像の保存に失敗しました: " + err);
            }});
        }}
        </script>
    </body>
    </html>
    """

    components.html(html_content, height=800, scrolling=True)