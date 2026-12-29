import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite://")
os.environ.setdefault("OPENID_CONFIGURATION", "http://localhost/.well-known/openid-configuration")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import crud
import models
import schemas
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


class CrudTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)
        async with self.engine.begin() as connection:
            await connection.run_sync(models.Base.metadata.create_all)

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def test_get_user_creates_user_and_returns_existing_user(self):
        async with self.session_factory() as session:
            first = await crud.get_user(session, "alice")
            second = await crud.get_user(session, "alice")

            users = (await session.execute(select(models.User))).scalars().all()

        self.assertEqual(first.id, "alice")
        self.assertEqual(second.id, "alice")
        self.assertEqual([user.id for user in users], ["alice"])

    async def test_create_token_reassigns_existing_token(self):
        async with self.session_factory() as session:
            original = await crud.create_token(session, "alice", "device-token")
            reassigned = await crud.create_token(session, "bob", "device-token")

            tokens = (await session.execute(select(models.NotificationToken))).scalars().all()

        self.assertEqual(original.id, reassigned.id)
        self.assertEqual(reassigned.user_id, "bob")
        self.assertEqual(len(tokens), 1)

    async def test_get_announcements_returns_only_ones_for_user(self):
        async with self.session_factory() as session:
            await crud.get_user(session, "alice")
            await crud.get_user(session, "bob")
            await crud.create_announcement(
                session,
                schemas.AnnouncementCreate(
                    title="Service update",
                    description="Scheduled maintenance",
                    content="The service will be unavailable briefly.",
                    recipients=["alice"],
                ),
            )

            alice_announcements = await crud.get_announcements(session, "alice")
            bob_announcements = await crud.get_announcements(session, "bob")

        self.assertEqual([announcement.title for announcement in alice_announcements], ["Service update"])
        self.assertEqual(bob_announcements, [])


if __name__ == "__main__":
    unittest.main()