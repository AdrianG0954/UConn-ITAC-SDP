"""Tests for User Repository"""
from uuid import uuid4

import pytest

from backend.db_models.users import RoleEnum
from backend.repository.users_repository import UserRepository
from backend.services.user_service import hash_password
from tests.backend.conftest import NON_EXISTING_ID

@pytest.mark.asyncio
async def test_create_user(db_session):
    """Test user creation with valid and invalid credentials"""
    repo = UserRepository(db_session)
    
   # Create a user to delete
    email = "test@example.com"
    password="password" 
    first_name = "Bill"
    last_name = "Rogers"
    hashed_password = hash_password(password)

    user_id = await repo.add_user(email=email, first_name=first_name, last_name=last_name,password_hash=hashed_password) 
    await db_session.flush()

    assert user_id is not None
    
    user = await repo.get_user_by_email(email)
    assert user is not None
    assert user.id == user_id
    assert user.email == email 
    assert user.first_name == first_name
    assert user.last_name == last_name
    assert user.is_active == False
    assert user.reset_password == False 
    assert user.must_change_password == False
    assert user.session_version == 1
    assert user.password_hash == hashed_password
    assert user.role == RoleEnum.USER

    # Test user creation with duplicate user
    with pytest.raises(Exception):
        user_id = await repo.add_user(email=email, 
                                      first_name=first_name, 
                                      last_name=last_name,
                                      password_hash=hashed_password) 
        # flush to raise exception (if any)
        await db_session.flush()


@pytest.mark.asyncio
async def test_update_user(db_session):
    repo = UserRepository(db_session)

   # Create a user to delete
    email = "test@example.com"
    password="password" 
    first_name = "Bill"
    last_name = "Rogers"
    hashed_password = hash_password(password)

    user_id = await repo.add_user(email=email, first_name=first_name, last_name=last_name,password_hash=hashed_password) 
    await db_session.flush()

    # now update is_active column
    updated = await repo.update_user(user_id, is_active=True)

    # fetch updated user
    updated_user = await repo.get_user_by_email(email)
    assert updated_user is not None
    assert updated_user.id == user_id
    assert updated_user.email == email
    assert updated_user.first_name == first_name
    assert updated_user.last_name == last_name
    assert updated_user.is_active == True
    assert updated_user.password_hash == hashed_password
    assert updated_user.reset_password == False 
    assert updated_user.must_change_password == False
    assert updated_user.session_version == 1
    assert updated_user.role == RoleEnum.USER

    # now update role column
    updated = await repo.update_user(user_id, role=RoleEnum.ADMIN)

    # fetch updated user
    updated_user = await repo.get_user_by_email(email)
    assert updated_user is not None
    assert updated_user.id == user_id
    assert updated_user.email == email
    assert updated_user.first_name == first_name
    assert updated_user.last_name == last_name
    assert updated_user.is_active == True
    assert updated_user.password_hash == hashed_password
    assert updated_user.reset_password == False 
    assert updated_user.must_change_password == False
    assert updated_user.session_version == 1
    assert updated_user.role == RoleEnum.ADMIN

    # now update reset_password and must_change_password, session, and and password
    new_password = "9uiwhfsdj"
    new_hashed_password = hash_password(new_password)
    updated = await repo.update_user(user_id, reset_password=True, must_change_password=True, session_version=2,password=new_hashed_password)

    # fetch updated user
    updated_user = await repo.get_user_by_id(user_id)
    assert updated_user is not None
    assert updated_user.id == user_id
    assert updated_user.email == email
    assert updated_user.first_name == first_name
    assert updated_user.last_name == last_name
    assert updated_user.is_active == True
    assert updated_user.password_hash == new_hashed_password
    assert updated_user.reset_password == True 
    assert updated_user.must_change_password == True
    assert updated_user.session_version == 2
    assert updated_user.role == RoleEnum.ADMIN

    # now update first_name, last_name, and email
    new_first_name = "Test"
    new_last_name = "User"
    new_email = "test8@test.com"
    updated = await repo.update_user(user_id, first_name=new_first_name, last_name=new_last_name, email=new_email )

    # fetch updated user
    updated_user = await repo.get_user_by_id(user_id)
    assert updated_user is not None
    assert updated_user.id == user_id
    assert updated_user.email == new_email
    assert updated_user.first_name == new_first_name
    assert updated_user.last_name == new_last_name
    assert updated_user.is_active == True
    assert updated_user.password_hash == new_hashed_password
    assert updated_user.reset_password == True 
    assert updated_user.must_change_password == True
    assert updated_user.session_version == 2
    assert updated_user.role == RoleEnum.ADMIN
    
    # Test updating with non-existing user 
    updated = await repo.update_user(uuid4(), role=None, password=new_password)
    assert updated is None

@pytest.mark.asyncio
async def test_delete_user(db_session):
    repo = UserRepository(db_session)

    # Create a user to delete
    email = "test@example.com"
    password="password" 
    first_name = "Bill"
    last_name = "Rogers"
    hashed_password = hash_password(password)

    user_id = await repo.add_user(email=email, first_name=first_name, last_name=last_name,password_hash=hashed_password) 
    await db_session.flush()

    await repo.delete_user(user_id)

    # Verify user is deleted
    deleted_user = await repo.get_user_by_email(email)
    assert deleted_user is None

    # Test deleting non-existing user (should not raise exception)
    await repo.delete_user(NON_EXISTING_ID)
    assert True # If we reach this point without exception, the test passes

@pytest.mark.asyncio
async def test_get_user(db_session):
    repo = UserRepository(db_session)

   # Create a user to delete
    email = "test@example.com"
    password="password" 
    first_name = "Bill"
    last_name = "Rogers"
    hashed_password = hash_password(password)

    user_id = await repo.add_user(email=email, first_name=first_name, last_name=last_name,password_hash=hashed_password)

    await db_session.flush()

    # Test retrieving the user by email 
    user = await repo.get_user_by_email(email)
    assert user is not None
    assert user.id == user_id
    assert user.email == email
    assert user.first_name == first_name
    assert user.last_name == last_name
    assert user.is_active == False 
    assert user.password_hash == hashed_password
    assert user.reset_password == False 
    assert user.must_change_password == False
    assert user.session_version == 1
    assert user.role == RoleEnum.USER

    # Test retrieving the user by id
    user = await repo.get_user_by_id(user_id)
    assert user is not None
    assert user.id == user_id
    assert user.email == email
    assert user.first_name == first_name
    assert user.last_name == last_name
    assert user.is_active == False 
    assert user.password_hash == hashed_password
    assert user.reset_password == False 
    assert user.must_change_password == False
    assert user.session_version == 1
    assert user.role == RoleEnum.USER

    # Test retrieving a non-existing job
    user = await repo.get_user_by_email("NON_EXISTING_ID")
    assert user is None
