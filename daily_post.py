
import os
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]
TELEGRAM_CONTACT = os.environ["TELEGRAM_CONTACT"]

# 게시할 비공개 채널
CHANNEL_ID = -1003927382958

# 매일 게시할 문구
MESSAGE = f"""🎊 새해 연초 랠리 시작! 새로운 상승 기회, 놓치지 마세요! 🚀

새해를 맞아 시장에 연초 랠리에 대한 기대감이 커지고 있습니다.
새로운 한 해가 시작된 만큼 시장 흐름을 정확히 파악하고 좋은 매매 기회를 선점하는 것이 중요합니다!

현재 보유 포지션이나 매매 방향 때문에 고민하고 계신다면, 새해를 맞아 새로운 대응 전략을 살펴보세요! 😊

🎁 계좌 이용 특별 혜택
✅ 저렴한 수수료 혜택
✅ 실시간 매매픽 제공
✅ 다수 이용 시 페이백 혜택

💬 계좌 이용 방법부터 증거금, 수수료까지 궁금하신 내용은 1:1로 안내해 드립니다.

📲 1:1 무료 상담 문의
👉 텔레그램 {TELEGRAM_CONTACT}

🎯 새롭게 시작된 2027년, 연초 랠리에 대한 기대감!
좋은 기회는 준비된 사람에게 찾아옵니다.
새해 첫 시장부터 매매 전략을 새롭게 점검하고 기회를 잡아보세요! 🔥
"""

async def main():
    client = TelegramClient(
        StringSession(SESSION_STRING),
        API_ID,
        API_HASH
    )

    await client.start()
    await client.send_message(CHANNEL_ID, MESSAGE)
    print("자동 게시 완료")
    await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
