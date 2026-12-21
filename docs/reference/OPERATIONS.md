# 서버에서 쓰기와 예약 실행

명령은 `outbound.py`가 있는 폴더에서 실행하세요. Windows에서는 `python3`을 `py -3`으로 바꿉니다.

## Linux 서버에 키트 올리기

1. `wizard.html`에서 **서버 · 원격 설치**를 고릅니다. 서버 주소, 사용자 이름, SSH 포트, 로컬 개인키 경로를 입력해 `setup.json`을 저장합니다.
2. `python3 outbound.py server plan --config setup.json`으로 키와 접속 설정을 확인합니다. 새 키를 선택한 경우 `python3 outbound.py server keygen --config setup.json`으로 만든 뒤, 서버 제공자 콘솔이나 관리자에게 **`.pub` 공개키만** 등록합니다. 개인키와 비밀번호는 설정 파일이나 채팅에 넣지 마세요.
3. 서버 콘솔이나 관리자에게서 서버의 SSH 지문을 받습니다. 아래 예시를 확인한 값으로 바꾸고, 접속 화면의 지문이 같을 때만 승인하세요.

   ```sh
   python3 outbound.py server trust --config setup.json --fingerprint 'SHA256:확인한_지문'
   ```

4. 아래 두 명령으로 서버 환경을 확인하고 새 폴더에 키트를 복사합니다.

   ```sh
   python3 outbound.py server probe --config setup.json
   python3 outbound.py server deploy --config setup.json
   ```

5. 결과의 `remote_path`로 접속해 서버에서 설치합니다. 사용하는 모델과 채널의 인증은 서버에서 진행하세요.

   ```sh
   python3 outbound.py installer setup --config setup.json
   ```

## 주기적으로 조사하기

1. `wizard.html`에서 예약 실행을 켜고 시각과 시간대를 정합니다. macOS와 Windows에서는 컴퓨터 시간대도 맞추세요.
2. 같은 기기에서 계획을 보고 실제로 한 번 실행해 결과와 초안을 확인합니다.

   ```sh
   python3 outbound.py operations plan --config setup.json
   python3 outbound.py operations run-once --config setup.json
   ```

3. 수동 실행이 성공하면 같은 설정으로 예약을 등록합니다. 설치 위치나 볼트를 직접 지정했다면 모든 명령에 같은 `--home`과 `--vault`를 사용하세요.

   ```sh
   python3 outbound.py operations install --config setup.json --apply --verify
   python3 outbound.py operations status --config setup.json
   ```

예약을 해제하려면 `python3 outbound.py operations disable --config setup.json --apply`를 실행합니다. 외부 서비스와 서버를 연결했다면 실제 조사 완료와 재시작 후 예약 실행을 해당 기기에서 확인하세요.

## 서버 노트를 내 컴퓨터로 가져오기

신뢰한 서버의 주소, 사용자, SSH 키 경로와 두 폴더 경로를 입력합니다. 계획을 확인한 뒤 같은 명령에서 `plan`을 `pull`로 바꾸면 서버의 Markdown 노트를 가져옵니다.

```sh
python3 outbound.py sync plan --config setup.json \
  --host server.example.com --user ubuntu --port 22 --key ~/.ssh/id_ed25519 \
  --remote-vault /srv/hermes/vault --local-vault ~/Documents/Hermes-GTM
```

가져올 수 있는 범위는 `Dashboard.md`와 `Accounts`, `Drafts`, `Evidence`, `Inbox`, `Review`, `Runs`, `Scores` 안의 Markdown입니다. 같은 파일을 양쪽에서 수정했다면 결과의 충돌 목록을 확인하세요. 키트는 로컬 메모를 보존하고, 합칠 수 없는 노트는 별도로 남깁니다.
