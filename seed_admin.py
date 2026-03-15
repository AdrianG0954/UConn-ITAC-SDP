import asyncio
from uuid import UUID
from sqlalchemy import select

from backend.repository.config import get_db_session
from backend.db_models.users import Users


async def create_admin_if_not_exists():
    async with get_db_session() as session:

        result = await session.execute(
            select(Users).where(Users.email == "test@example.com")
        )

        existing = result.scalar_one_or_none()

        if existing:
            print("Admin user already exists")
            return

        admin = Users(
            id=UUID("00000000-0000-0000-0000-000000000002"),
            email="test@example.com",
            password_hash="iyewugsdhkfjiuhs",
        )

        session.add(admin)
        await session.commit()

        print("Admin user created")


if __name__ == "__main__":
    asyncio.run(create_admin_if_not_exists())
