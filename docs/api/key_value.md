# Key-Value 설정 DB & API 가이드
**최신개정일:** 2026-05-15

## DB 구조

##key-value DB
```sql
CREATE TABLE key_value (
    key TEXT PRIMARY KEY,
    value TEXT,
    writing_permission_level INTEGER NOT NULL
        REFERENCES user_role(level) ON DELETE RESTRICT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```
### SQL관련

```sql
CREATE TRIGGER key_value_updated_at
AFTER UPDATE OF value ON key_value
FOR EACH ROW
WHEN NEW.updated_at = OLD.updated_at
BEGIN
    UPDATE key_value
    SET updated_at = CURRENT_TIMESTAMP
    WHERE key = NEW.key;
END;
```

## 현재 등록된 key-value

| key | value | description |
|-----|-------|-------------|
| footer-message | `서울대학교 컴퓨터 연구회\n회장 XXX 010-xxxx-xxxx\nscsc.snu@gmail.com` | 푸터에 들어가는 문자열 |
| president | `<hash-of-main-president> \|\| null` | 회장에 해당하는 유저의 해쉬값(유저는 반드시 president 권한이어야 함) |
| vice-president | `<hash-of-vice-president>;<hash> \|\| null` | 부회장에 해당하는 유저의 해쉬값을 세미콜론으로 concat한 값(유저는 반드시 president 권한이어야 함) |
| president-name | `XXX` | 회장 이름 |
| vice-president-name | `XXX;XXX` | 부회장의 이름을 세미콜론으로 concat한 값 |
| president-phone | `010-xxxx-xxxx` | 회장 전화번호 |
| vice-president-phone | `010-xxxx-xxxx;010-xxxx-xxxx` | 부회장의 전화번호를 세미콜론으로 concat한 값 |
| group-recruitment-deadline | `YYYY-MM-DD` 또는 빈 문자열 | SIG/PIG/소모임 모집 마감일. 수정 API는 실제 날짜인 `YYYY-MM-DD` 또는 빈 값만 허용한다. 운영진 메인 화면의 모집 마감일 관리 패널에서 회장이 설정하며, 학기가 변경되면 자동으로 비워진다. |
| enrollment_grant_until | `year-semester` | 지금 등록 시 부여할 마지막 등록 학기. 예를 들어, 2026 여름학기로 설정하려면 `2026-2`로 설정한다.  |
| TEXT_DEPOSIT_ACC | `국민은행 942902-02-054136 (강명석)` | 회비 입금 계좌 안내 문구 |
| TEXT_DISCORD_INVITE_LINK | `https://discord.gg/SmXFDxA7XE` | 디스코드 초대 링크 |
| TEXT_KAKAO_INVITE_LINK | `https://invite.kakao.com/tc/II2yiLsQhY` | 카카오톡 오픈채팅 초대 링크 |

## API 구조

## key-value 관련 API(/api/kv)

- uniquely existed value, runtime-modifiable config value 등 key-value를 필요로 하는 값들을 관리하는 API

---

### GET key-value

- **Method**: `GET`
- **URL**: `/api/kv/{key}`
- **Response 예시**:
  ```json
  {
    "key": "footer-message",
    "value": "서울대학교 컴퓨터 연구회\n회장 XXX 010-xxxx-xxxx\nscsc.snu@gmail.com"
  }
  ```
- **Status Codes**:
  - `200 OK`
  - `404 Not Found`: 존재하지 않는 키

- **Method**: `GET`
- **URL**: `/api/kvs?q=key1&q=key2...`
- **Response 예시**:
  ```json
  [
    {
      "key": "footer-message",
      "value": "서울대학교 컴퓨터 연구회\n회장 XXX 010-xxxx-xxxx\nscsc.snu@gmail.com"
    },
    {
      "key": "president",
     "value": "<hash-of-main-president>"
    },
    {
      "key": "vice-president",
      "value": "<hash-of-vice-president>"
    }
  ]
  ```

- query가 없으면 전부 반환
- query가 있으면 이름이 일치하는 것만 반환

### post 
- **Method**: `POST`
- **URL**: `/api/kv/{key}/update`
- **Request Body**:
  ```json
  {
    "value": "새로운 값"
  }
  ```
- **Status Codes**:
  - `200 OK`
  - `401/403`: 인증 실패 또는 권한 부족
  - `404 Not Found`: 존재하지 않는 키
  - `400 Bad Request`: `group-recruitment-deadline` 값이 실제 `YYYY-MM-DD` 날짜나 빈 값이 아닌 경우
