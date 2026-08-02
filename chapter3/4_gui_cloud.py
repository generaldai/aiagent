import feedparser
import asyncio
import os
import streamlit as st
from strands import Agent,tool
from dotenv import load_dotenv

os.environ['AWS_ACCESS_KEY_ID'] = st.secrets['AWS_ACCESS_KEY_ID']
os.environ['AWS_SECRET_ACCESS_KEY'] = st.secrets['AWS_SECRET_ACCESS_KEY']
os.environ['AWS_DEFAULT_REGION'] = st.secrets['AWS_DEFAULT_REGION']

load_dotenv()

# ツールを定義
@tool
def get_aws_update(service_name: str) -> list:

    """
    AWSのサービスの最新アップデート情報を取得するツール
    """
    feed = feedparser.parse("https://aws.amazon.com/jp/about-aws/whats-new/recent/feed/")
    result = []

    for entry in feed.entries:
        # 件名にサービス名が含まれているかんチェック
        if service_name.lower() in entry.title.lower():
            result.append({
                "published": entry.get("published","N/A"),
                "summary": entry.get("summary",""),
            })
            if len(result) >= 3:
                break

    return result

agent = Agent(
    model="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    tools=[get_aws_update]
)

# 入力画面の描写
st.title("AWSの最新アップデート情報")
service_name = st.text_input("アップデータ情報を知りたいサービス名を入力してください｀：")

async def process_stream(service_name,container):
    text_holder = container.empty()
    response = ""
    prompt = f"AWSの{service_name}の最新アップデート情報を、日付付きで要約して"

    # エージェントからのストリーミングレスポンスを処理
    async for chunk in agent.stream_async(prompt):
        if isinstance(chunk,dict):
            event = chunk.get("event", {})

        # ツール実行を検出して表示
        if "contentBlockStart" in event:
            tool_user = event["contentBlockStart"].get("start",{}).get("toolUse",{})
            tool_name = tool_user.get("name")

            # バッファをクリア
            if response:
                text_holder.markdown(response)
                response = ""

            # ツール実行のメッセージ表示
            container.info(f"🧰{tool_name}　ツール実行中・・・")
            text_holder = container.empty()

        # テキストを抽出してリアルタイム表示
        if text := chunk.get("data"):
            response += text
            text_holder.markdown(response)

if st.button("確認"):
    if service_name:
        with st.spinner("エージェントが情報を取得中・・・"):
            container = st.container()
            asyncio.run(process_stream(service_name,container))
    else:
        st.warning("サービス名を入力してください。")


