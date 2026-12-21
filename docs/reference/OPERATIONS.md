# 서버 설치와 예약 실행

서버에서 키트를 돌리거나 정해진 시간에 조사를 반복할 때 쓰는 안내입니다. 명령은 `outbound.py`가 있는 폴더에서 실행하세요. Windows에서는 `python3`을 `py -3`으로 바꿉니다.

## Linux 서버에 키트 올리기

1. 내 컴퓨터에서 `wizard.html`을 엽니다. **실행 대상**은 **Server · Linux 서버**, **설치 위치**는 **이 기기에서 원격 서버로 연결**을 고르세요. 서버 주소, 사용자 이름, SSH 포트, 키 파일 경로를 입력하고 `setup.json`을 키트 폴더에 저장하세요.
2. `python3 outbound.py server plan --config setup.json`으로 접속 설정을 확인합니다. 새 키를 쓰려면 `python3 outbound.py server keygen --config setup.json`으로 키를 만드세요. 서버 관리자나 서버 관리 화면에 **`.pub` 공개키만** 등록합니다. 개인키와 비밀번호는 설정 파일이나 채팅에 넣지 마세요.
3. 서버 관리자나 서버 관리 화면에서 SSH 지문을 확인하세요. 아래 예시의 지문을 그 값으로 바꾸세요. 접속 화면에도 같은 지문이 뜨면 승인합니다.

   ```sh
   python3 outbound.py server trust --config setup.json --fingerprint 'SHA256:확인한_지문'
   ```

4. 첫 줄로 서버에 접속할 수 있는지 확인하세요. 둘째 줄을 실행하면 서버의 새 폴더에 키트를 복사합니다.

   ```sh
   python3 outbound.py server probe --config setup.json
   python3 outbound.py server deploy --config setup.json
   ```

5. 서버에 접속해 `remote_path`에 나온 폴더로 이동한 뒤 아래 명령을 실행하세요. AI 모델이나 메신저를 연결하려면 서버에서 로그인하거나 인증하세요.

   ```sh
   python3 outbound.py installer setup --config setup.json
   ```

## 정해진 시간에 조사하기

1. `wizard.html`에서 **정기 예약 실행 준비**를 켜고 주기와 시간대를 정하세요. 매일 실행하려면 시각도 고릅니다. macOS와 Windows에서는 컴퓨터 시간대도 맞추세요. 바꾼 설정은 `setup.json`으로 저장합니다.
2. 예약을 걸 기기에서 첫 줄로 계획을 확인하세요. 둘째 줄로 한 번 실행해 조사 결과와 초안을 읽어 봅니다.

   ```sh
   python3 outbound.py operations plan --config setup.json
   python3 outbound.py operations run-once --config setup.json
   ```

3. 수동 실행에서 결과를 확인했다면 예약을 등록하고 상태를 확인하세요. 설치나 영업 기록 폴더를 직접 정했다면 모든 명령에 같은 `--home`과 `--vault` 값을 쓰세요.

   ```sh
   python3 outbound.py operations install --config setup.json --apply --verify
   python3 outbound.py operations status --config setup.json
   ```

예약을 끄려면 `python3 outbound.py operations disable --config setup.json --apply`를 실행하세요. 서버나 외부 서비스를 연결했다면 그 기기에서 조사가 끝까지 되는지, 재시작 후에도 예약대로 실행되는지 확인하세요.

## 서버 노트를 내 컴퓨터로 가져오기

접속을 승인한 서버의 주소, 사용자 이름, 포트, 키 경로와 두 영업 폴더 경로를 넣어 내 컴퓨터에서 실행하세요. 가져올 내용이 맞으면 같은 명령에서 `plan`을 `pull`로 바꿔 실행합니다.

```sh
python3 outbound.py sync plan --config setup.json --host server.example.com --user ubuntu --port 22 --key ~/.ssh/id_ed25519 --remote-vault /srv/hermes/vault --local-vault ~/Documents/Hermes-GTM
```

`Dashboard.md`와 `Accounts`, `Drafts`, `Evidence`, `Inbox`, `Review`, `Runs`, `Scores` 안의 Markdown 노트를 가져옵니다. 같은 노트를 양쪽에서 고쳤다면 결과의 충돌 목록을 확인하세요. 키트는 내 컴퓨터에 있는 메모를 보존하고 합치지 못한 노트는 따로 저장합니다.
