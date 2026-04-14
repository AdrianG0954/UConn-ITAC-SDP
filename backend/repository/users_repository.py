from uuid import uuid4, UUID
from typing import Optional, Dict, Any, List


from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete

from backend.db_models.users import Users, RoleEnum
from backend.endpoints.schemas import GetUsersQueryParams, SortDirection

class UserRepository:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def add_user(
            self, 
            email: str, 
            first_name: str,
            last_name: str,
            password_hash: str
        ) -> UUID:
        """
        Create a new User in the database
        """
    
        user_id = uuid4()
        new_user = Users(
            id=user_id,
            email = email, 
            first_name = first_name,
            last_name = last_name,
            password_hash=password_hash
        )
        self.db_session.add(new_user)

        return user_id 
    
    async def get_user_by_email(
            self,
            email: str,
    ) -> Optional[Users]:
        """
        Gets a user by email and is used when logging in
        """
        stmt = select(Users).where(
            Users.email == email)
        res = await self.db_session.execute(stmt) 
        return res.scalar_one_or_none()
    
    async def get_user_by_id(
            self,
            user_id: UUID,
    ) -> Optional[Users]:
        """
        Gets a user by id and is used when admin needs to reset password
        """
        stmt = select(Users).where(
            Users.id == user_id)
        res = await self.db_session.execute(stmt) 
        return res.scalar_one_or_none()
    
    async def update_user(
            self, 
            user_id: UUID,
            first_name: Optional[str] = None,
            last_name: Optional[str] = None,
            role: Optional[RoleEnum] = None, 
            email: Optional[str] = None,
            password: Optional[str] = None, 
            is_active: Optional[bool] = None,
            reset_password: Optional[bool] = None,
            must_change_password: Optional[bool] = None,
            session_version: Optional[int] = None,
        ) -> Optional[UUID]:
        """
        Updates user with with new information
        """
        updates: Dict[str, Any] = {}
       
        if first_name is not None:
            updates['first_name'] = first_name 
        if last_name is not None:
            updates['last_name'] = last_name
        if role is not None:
            updates['role'] = role
        if email is not None:
            updates['email'] = email
        if password is not None:
            updates['password_hash'] = password
        if is_active is not None:
            updates['is_active'] = is_active
        if reset_password is not None:
            updates['reset_password'] = reset_password
        if must_change_password is not None:
            updates['must_change_password'] = must_change_password
        if session_version is not None:
            updates['session_version'] = session_version

        if not updates:
            return user_id

        stmt = update(Users).where(Users.id == user_id).values(**updates).returning(Users.id)
        res = await self.db_session.execute(stmt)

        return res.scalar_one_or_none()
    
    async def get_users(
            self, 
            user_id: UUID,
            query_params: Optional[GetUsersQueryParams] = None
        ) -> List[Users]:
        """
        Gets all users and optionally filters/sorts them.
        """

        stmt = select(Users).where(Users.id != user_id)

        if query_params and query_params.is_active is not None:
            stmt = stmt.where(Users.is_active == query_params.is_active)

        if query_params and query_params.role is not None:
            stmt = stmt.where(Users.role == query_params.role)

        if query_params and query_params.reset_password is not None:
            stmt = stmt.where(Users.reset_password == query_params.reset_password)

        if query_params and query_params.sort_by and query_params.sort_direction:
            user_column = getattr(Users, query_params.sort_by.value)
            if query_params.sort_direction == SortDirection.ASC:
                stmt = stmt.order_by(user_column.asc())
            else:
                stmt = stmt.order_by(user_column.desc())

        res = await self.db_session.execute(stmt)
        return list(res.scalars().all())
    
    async def delete_user(
            self, 
            user_id: UUID,
        ) -> None:
        """
        Deletes user
        """
        stmt = delete(Users).where(Users.id == user_id)
        await self.db_session.execute(stmt)
