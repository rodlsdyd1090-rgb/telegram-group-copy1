
import os
import json
import time

from telethon.sync import TelegramClient
from telethon.sessions import StringSession
from telethon.tl import types

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]

SOURCE_ID = int(os.environ["SOURCE_CHANNEL_ID"])
DESTINATION_ID = int(os.environ["DESTINATION_GROUP_ID"])

# 목적지 그룹의 해외증시 주제 ID
TOPIC_ID = 24

STATE_FILE = "state.json"

# 미디어 다운로드 재시도 설정
DOWNLOAD_RETRIES = 5
DOWNLOAD_RETRY_DELAY = 10

# 원본 삭제 여부를 한 번에 확인할 게시물 수
CHECK_BATCH_SIZE = 100


def find_dialog(client, target_id):
    for dialog in client.iter_dialogs():
        if dialog.id == target_id:
            return dialog.entity

    raise ValueError(
        f"그룹 또는 채널을 찾을 수 없습니다: {target_id}"
    )


def save_state(state):
    temp_file = STATE_FILE + ".tmp"

    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)

    os.replace(temp_file, STATE_FILE)


def download_with_retry(client, message):
    for attempt in range(1, DOWNLOAD_RETRIES + 1):
        try:
            if not client.is_connected():
                print("텔레그램 연결 복구 시도...")
                client.connect()

            media_path = client.download_media(message)

            if media_path and os.path.exists(media_path):
                print(
                    f"미디어 다운로드 성공: {message.id} "
                    f"({attempt}/{DOWNLOAD_RETRIES}회)"
                )
                return media_path

            raise RuntimeError("다운로드 결과가 비어 있습니다.")

        except Exception as e:
            print(
                f"미디어 다운로드 실패: {message.id} "
                f"({attempt}/{DOWNLOAD_RETRIES}회): {e}"
            )

            if attempt < DOWNLOAD_RETRIES:
                print(
                    f"{DOWNLOAD_RETRY_DELAY}초 후 재시도합니다."
                )
                time.sleep(DOWNLOAD_RETRY_DELAY)

    raise RuntimeError(
        f"미디어 다운로드 최종 실패: {message.id}"
    )


with TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH,
    connection_retries=5,
    retry_delay=5,
    request_retries=5,
    timeout=60,
    auto_reconnect=True
) as client:

    source = find_dialog(client, SOURCE_ID)
    destination = find_dialog(client, DESTINATION_ID)

    # 저장된 진행 위치 불러오기
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)

        state.setdefault("last_id", 0)
        state.setdefault("copies", {})

    else:
        latest = client.get_messages(source, limit=1)
        last_id = latest[0].id if latest else 0

        state = {
            "last_id": last_id,
            "copies": {}
        }

        save_state(state)

        print("최초 실행 완료. 이후 새 게시물부터 감시합니다.")
        raise SystemExit

    # 1. 원본 게시물 삭제 여부 확인 (100개씩 묶어서 확인)
    copy_items = list(state["copies"].items())

    for start in range(0, len(copy_items), CHECK_BATCH_SIZE):
        batch = copy_items[start:start + CHECK_BATCH_SIZE]

        source_ids = [
            int(source_message_id)
            for source_message_id, _ in batch
        ]

        originals = client.get_messages(
            source,
            ids=source_ids
        )

        for (source_message_id, destination_ids), original in zip(
            batch, originals
        ):
            if original is None:
                client.delete_messages(
                    destination,
                    destination_ids
                )

                print(
                    f"원본 삭제 확인: {source_message_id} "
                    "→ 목적지 복사본 삭제 완료"
                )

                del state["copies"][source_message_id]
                save_state(state)

    # 2. 새 게시물 확인
    messages = list(
        client.iter_messages(
            source,
            min_id=state["last_id"],
            reverse=True,
            limit=100
        )
    )

    if not messages:
        print("새 게시글이 없습니다.")

    for message in messages:
        destination_ids = []

        # 웹페이지 미리보기는 실제 첨부파일이 아니므로 제외
        is_webpage_preview = isinstance(
            message.media,
            types.MessageMediaWebPage
        )

        # 3. 실제 사진·동영상·파일인 경우
        if message.media and not is_webpage_preview:

            media_path = download_with_retry(
                client, message
            )

            try:
                sent = client.send_file(
                    destination,
                    media_path,
                    caption=message.message or "",
                    reply_to=TOPIC_ID
                )

            finally:
                if os.path.exists(media_path):
                    os.remove(media_path)

            if isinstance(sent, list):
                destination_ids = [
                    item.id for item in sent
                ]
            else:
                destination_ids = [sent.id]

        # 4. 일반 글 또는 웹링크 게시물인 경우
        elif message.message:
            sent = client.send_message(
                destination,
                message.message,
                link_preview=True,
                reply_to=TOPIC_ID
            )

            destination_ids = [sent.id]

        # 5. 원본과 복사본 ID 연결 기록
        if destination_ids:
            state["copies"][str(message.id)] = destination_ids

        state["last_id"] = message.id
        save_state(state)

        print(
            f"게시물 복사 완료: {message.id} "
            f"→ 해외증시 주제({TOPIC_ID})"
        )

    print("작업 완료")
