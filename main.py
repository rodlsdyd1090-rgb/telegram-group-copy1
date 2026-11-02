import os
import json
from telethon.sync import TelegramClient
from telethon.sessions import StringSession

# GitHub Secrets에서 정보 가져오기
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]

SOURCE_ID = int(os.environ["SOURCE_CHANNEL_ID"])
DESTINATION_ID = int(os.environ["DESTINATION_GROUP_ID"])

STATE_FILE = "state.json"


def find_dialog(client, target_id):
    for dialog in client.iter_dialogs():
        if dialog.id == target_id:
            return dialog.entity
    raise ValueError(
        f"그룹을 찾을 수 없습니다. ID 확인 필요: {target_id}"
    )


with TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH
) as client:

    source = find_dialog(client, SOURCE_ID)
    destination = find_dialog(client, DESTINATION_ID)

    # 마지막으로 복사한 게시글 ID 확인
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            last_id = json.load(f)["last_id"]

    else:
        # 최초 실행에서는 과거 게시물을 복사하지 않고
        # 현재 가장 최근 게시글부터 감시 시작
        latest = client.get_messages(source, limit=1)

        last_id = latest[0].id if latest else 0

        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump({"last_id": last_id}, f)

        print("최초 실행 완료. 이후 새 게시물부터 감시합니다.")
        raise SystemExit

    # 새 게시글 확인
    messages = list(
        client.iter_messages(
            source,
            min_id=last_id,
            reverse=True,
            limit=100
        )
    )

    if not messages:
        print("새 게시글이 없습니다.")

    for message in messages:

        if message.media:
            # 사진 및 미디어 다운로드 후 새 메시지로 전송
            media_path = client.download_media(message)

            if media_path:
                try:
                    client.send_file(
                        destination,
                        media_path,
                        caption=message.message or ""
                    )
                    print(f"미디어 게시글 복사 완료: {message.id}")

                finally:
                    if os.path.exists(media_path):
                        os.remove(media_path)

        elif message.message:
            # 텍스트 게시글 복사
            client.send_message(
                destination,
                message.message,
                link_preview=False
            )
            print(f"텍스트 게시글 복사 완료: {message.id}")

        # 성공적으로 처리한 게시글 ID 저장
        last_id = message.id

    # 마지막 게시글 ID 기록
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"last_id": last_id}, f)

    print("작업 완료")
