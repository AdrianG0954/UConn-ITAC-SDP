import os
import asyncio
from uuid import UUID 

from backend.repository.config import get_db_session
from backend.db_models.users import Users, RoleEnum
from backend.services.user_service import hash_password
from backend.repository.users_repository import UserRepository

async def create_admin_if_not_exists():   
   admin_email = os.getenv("ADMIN_EMAIL")
   assert admin_email is not None, "ADMIN_EMAIL must be set"
   
   admin_password = os.getenv("ADMIN_PASSWORD")
   assert admin_password is not None, "ADMIN_PASSWORD must be set"
   
   hashed_password = hash_password(admin_password)

   async with get_db_session() as session:
        user_repo = UserRepository(session)
        admin = await user_repo.get_user_by_email(admin_email)

        if not admin:
                admin = Users(
                    id = UUID("00000000-0000-0000-0000-000000000002"),
                    email=admin_email,
                    first_name="John",
                    last_name="Doe",
                    password_hash=hashed_password,
                    is_active=True,
                    role=RoleEnum.ADMIN
                )
                session.add(admin)
                print("Admin user created")
        else:
                print("Admin user already exists")

if __name__ == '__main__':
    asyncio.run(create_admin_if_not_exists())
