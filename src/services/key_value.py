from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Optional, Sequence

from fastapi import Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError

from src.core import logger
from src.model import KeyValue, User
from src.repositories import KeyValueRepositoryDep


class KvUpdateBody(BaseModel):
    value: str


class KvService:
    GROUP_RECRUITMENT_DEADLINE_KEY = "group-recruitment-deadline"

    def __init__(self, kv_repository: KeyValueRepositoryDep):
        self.kv_repository = kv_repository

    def get_kv_value(self, key: str) -> KeyValue:
        entry = self.kv_repository.get_by_id(key)
        if entry is None:
            raise HTTPException(status_code=404, detail="unknown kv key")
        return entry

    def get_kv_values_by_keys(self, keys: Optional[list[str]]) -> Sequence[KeyValue]:
        return self.kv_repository.get_kv_values_by_keys(keys)

    def update_kv_value(
        self, key: str, current_user: User, body: KvUpdateBody
    ) -> KeyValue:
        kv_entry = self.kv_repository.get_by_id(key)
        if kv_entry is None:
            raise HTTPException(status_code=404, detail="unknown kv key")

        required_role = kv_entry.writing_permission_level
        if current_user.role < required_role:
            raise HTTPException(status_code=403, detail="insufficient permission")

        value = (
            self._normalize_group_recruitment_deadline(body.value)
            if key == self.GROUP_RECRUITMENT_DEADLINE_KEY
            else body.value
        )

        kv_entry.value = value
        try:
            updated_entry = self.kv_repository.update(kv_entry)
        except IntegrityError:
            raise HTTPException(status_code=400, detail="invalid kv value")

        logger.info(
            "info_type=kv_updated ; key=%s ; value=%s ; updater_id=%s",
            key,
            updated_entry.value,
            current_user.id,
        )

        return updated_entry

    @staticmethod
    def _normalize_group_recruitment_deadline(value: str) -> str:
        if not value.strip():
            return ""

        try:
            deadline = date.fromisoformat(value)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="group-recruitment-deadline must be YYYY-MM-DD or blank",
            )
        if deadline.isoformat() != value:
            raise HTTPException(
                status_code=400,
                detail="group-recruitment-deadline must be YYYY-MM-DD or blank",
            )
        return value

    def get_enrollment_grant_until(self) -> tuple[int, int]:
        grant_until_str = self.get_kv_value("enrollment_grant_until").value
        if grant_until_str is None:
            raise HTTPException(500, detail="enrollment_grant_until is null")
        until_year, until_semester = map(int, grant_until_str.split("-"))
        return until_year, until_semester

    def is_group_recruitment_deadline_passed(self) -> bool:
        entry = self.kv_repository.get_by_id(self.GROUP_RECRUITMENT_DEADLINE_KEY)
        if entry is None or not entry.value:
            return False

        try:
            deadline = date.fromisoformat(entry.value)
        except ValueError:
            return False
        if deadline.isoformat() != entry.value:
            return False

        seoul_timezone = timezone(timedelta(hours=9))
        today = datetime.now(timezone.utc).astimezone(seoul_timezone).date()
        return today > deadline

    def clear_group_recruitment_deadline(self) -> None:
        entry = self.kv_repository.get_by_id(self.GROUP_RECRUITMENT_DEADLINE_KEY)
        if entry is not None:
            entry.value = ""
            self.kv_repository.update(entry)


KvServiceDep = Annotated[KvService, Depends()]
