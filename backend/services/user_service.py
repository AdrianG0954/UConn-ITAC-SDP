import datetime
from datetime import timedelta 
import jwt 
import bcrypt
from uuid import UUID
import secrets
import string

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from fastapi.security import HTTPAuthorizationCredentials
from fastapi import Depends, HTTPException

from backend.endpoints.server import security, request_db_session
from backend.config import ACCESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY, ALGORITHM
from backend.endpoints.schemas import (CreateUserRequest, LoginRequest, ForgotPasswordRequest, GetUsersResponse, 
                                        GetUserResponse, GetUsersQueryParams, TokenResponse, ResetPasswordRequest, 
                                        UpdateUserProfileRequest, UpdateUserPasswordRequest)  
from backend.repository.users_repository import UserRepository
from backend.repository.query_objects.delete_user import delete_user_query
from backend.db_models.users import Users, RoleEnum
from backend.services.helpers import get_required_user_by_id
from backend.exceptions import  NotVerifiedError, DuplicateEmailError

class UserService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.users_repo = UserRepository(db_session)

    async def create_user_service(self, req: CreateUserRequest) -> UUID:
        """
        Adds a new user to the users table
        """
        try:
            email_normalzed = req.email.strip().lower()
            hashed_password = hash_password(req.password) 
            added_user_id = await self.users_repo.add_user(email_normalzed, req.first_name, req.last_name, hashed_password)
            await self.db_session.flush()
            return added_user_id
        except IntegrityError:
            # Log specific reason
            print(f"User creation failed: duplicate email ({email_normalzed})")
            # Raise safe message to client
            raise DuplicateEmailError("Unable to create account")
        except Exception as e:
            # Log specific reason
            print(f"User creation failed: {str(e)}")
             # Raise safe message to client
            raise Exception("Unable to create account")

    async def verify_user_account_service(self, user_id: UUID) -> None:
        """
        Verifies a user's account
        """
        try:
            id = await self.users_repo.update_user(user_id=user_id, is_active=True)
            
            if id is None:
                raise ValueError

            await self.db_session.flush()
        except ValueError:
            # Log specific reason
            print(f"Verify User Account failed: User with ID {user_id} does not exist")
            # Raise safe message to user
            raise ValueError("Verify User Account failed")
        except Exception as e:
            # Log specific reason
            print(f"Verify User Account failed: {str(e)}")
            # Raise safe message to user
            raise Exception("Verify User Account failed")

    async def update_role_service(self, user_id: UUID) -> None:
        """
        Updates a user's role to admin
        """
        try:
            user_to_verify = await get_required_user_by_id(self.db_session, user_id)
            if not user_to_verify.is_active:
                raise NotVerifiedError("Cannot update role: user account not verified")
        except ValueError:
            # Logging is done in get_required_user_by_id if a ValueError is raised
            raise ValueError("Update Role failed")

        try:
            id = await self.users_repo.update_user(user_id=user_id, role=RoleEnum.ADMIN)
            await self.db_session.flush()
            return id #type: ignore
        except Exception as e:
            # Log specific reason
            print(f"Update Role failed: {str(e)}")
            # Show safe message to user
            raise Exception("Update Role failed")

    async def forgot_password_service(self, data: ForgotPasswordRequest) -> None:
        """
        Set's reset_password column to true for the user who click forget password
        """
        try:
            normalized_email = data.email.strip().lower()
            user = await self.users_repo.get_user_by_email(normalized_email)

            # Do some guard checking and if any checks fail return the same generic message to the user to
            # avoid enumeration attacks

            if not user:
                # Log specific reason
                print("Forgot Password ignored: User not found")
                # Always return to pretend success
                return
            
            # Behind the scenes don't update reset_password to True if the user's account isn't verified 
            # or if must_change_password is True because it just doesn't make sense
            if not user.is_active:
                 # Log specific reason
                 print("Forgot Password ignored: User account not activated")
                 # Always return to pretend success
                 return
            
            if user.must_change_password:
                # Log specific reason
                print("Forgot Password ignored: User must wait until password reset process is finished")
                # Always return to pretend success
                return 

            # Don't have to check for None because we already verified the user exist 
            # with get_user_by_email
            await self.users_repo.update_user(user.id, reset_password=True)

            await self.db_session.flush()
        except Exception as e:
            # Log specific reason
            print(f"Forgot Password failed: {str(e)}")
            # Raise safe message for client
            raise Exception("Forgot Password failed")

    async def create_temp_password_service(self, user_id: UUID) -> str:
        """
        Responsible for generating a temporary password for the user
        """
        try:
            user = await get_required_user_by_id(self.db_session, user_id)
             # Additional check used in backend since frontend hides create_temp_password button
            if not user.is_active:
                raise NotVerifiedError("Cannot create temp password: user account not verified")
        except ValueError:
            # Logging is done in get_required_user_by_id if a ValueError is raised
            raise ValueError("Create Temp Password failed")

        try:
            temp_password = generate_secure_temp_password()
            hashed_temp_password = hash_password(temp_password)
            old_session_version = user.session_version
            await self.users_repo.update_user(user_id=user.id,
                                                  reset_password=False,
                                                  must_change_password=True, 
                                                  password=hashed_temp_password,
                                                  session_version=old_session_version+1)
            await self.db_session.flush()
            return temp_password 
        except Exception as e:
            print(f"Create Temp Password failed for yser with ID {user_id}: {str(e)}")
            raise Exception("Create Temp Password failed")

    async def reset_password_service(self, req: ResetPasswordRequest, user: Users) -> None:
        """ 
        Responsible for resetting a user's password
        """
        try:
            new_hashed_password = hash_password(req.new_password)
            current_session = user.session_version
            updated_user_id = await self.users_repo.update_user(user.id, 
                                                                reset_password=False, 
                                                                must_change_password=False,
                                                                password=new_hashed_password, 
                                                                session_version=current_session+1)            

            # When accessing through endpoints, make sure user exists
            if updated_user_id is None:
                raise ValueError
            
            await self.db_session.flush()
        except ValueError:
            # Log specific message 
            print(f"Reset password failed: User with ID {user.id} does not exist")
            # Raise safe message to user
            raise ValueError("Reset password failed")
        except Exception as e:
            # Log specific message 
            print(f"Reset password failed: {str(e)}")
            # Raise safe message to user
            raise Exception("Reset password failed")

    async def update_user_info_service(self, req: UpdateUserProfileRequest, user: Users) -> None:
        """
        Responsible for updating a user's information that a user can change 
        """
        try:
            email = req.email 
            
            if email is not None:
                email = email.strip().lower()

            updated_user_id = await self.users_repo.update_user(user_id=user.id, 
                                                                first_name=req.first_name,
                                                                last_name=req.last_name,
                                                                email=email
                                                                )
            if updated_user_id is None:
                raise ValueError

            await self.db_session.flush()
        except ValueError:
            # Log specific message
            print(f"Update User Info failed: User with ID {user.id} does not exist")
            # Raise safe message to client
            raise ValueError(f"Update User Info failed")
        except IntegrityError:
            print("Update User Info failed: Email is already taken")
            raise DuplicateEmailError("Email is already taken")
        except Exception as e:
            # Log specific message
            print(f"Update User Info failed: {str(e)}")
            # Raise safe message to client
            raise Exception("Update User Info failed")

    async def update_user_password_service(self, req: UpdateUserPasswordRequest, user: Users) -> None:
        """
        Responsible for updating a user's password in profile
        """
        try:
            new_password_hashed = hash_password(req.new_password)
            current_session = user.session_version

            updated_user_id = await self.users_repo.update_user(user_id=user.id, 
                                                                password=new_password_hashed,
                                                                session_version=current_session+1
                                                                )
            if updated_user_id is None:
                raise ValueError

            await self.db_session.flush()
        except ValueError:
            # Log specific message
            print(f"Update User Password failed: User with ID {user.id} does not exist")
            # Raise safe message to client
            raise ValueError(f"Update User Password failed")
        except Exception as e:
            print(f"Update User Password failed: {str(e)}")
            raise Exception("Update user password failed")

    async def delete_user_service(self, user_id: UUID) -> None:
        """
        Delete's a user from users and all its associated data including jobs and images from s3 
        """
        try:
            await delete_user_query(self.db_session, user_id)
        except Exception as e:
            print(f"Failed to delete user with ID {user_id}: {str(e)}")
            raise Exception("Failed to delete user")

    async def get_users_service(self, user: Users, query_params: GetUsersQueryParams ) -> list[GetUsersResponse]:
        """
        Resposible for getting all users besides logged in user
        """
        try:
            users = await self.users_repo.get_users(user.id, query_params)
            resp = [GetUsersResponse(id=user.id,
                                     first_name=user.first_name,
                                     last_name=user.last_name,
                                     role=user.role,
                                     is_active=user.is_active,
                                     reset_password=user.reset_password) for user in users]
            return resp
        except Exception:
            print("Failed to retrieve users")
            raise Exception("Failed to retrieve users")

    async def get_user_service(self, user: Users) -> GetUserResponse:
        """
        Gets a user's information based on their ID
        """
        try:
            return GetUserResponse(first_name=user.first_name, 
                                   last_name=user.last_name, 
                                   email = user.email,
                                   must_change_password=user.must_change_password)
        except Exception as e:
            # Log specific message
            print(f"Get user failed: {str(e)}")
            # Raise safe message to user
            raise Exception("Get user failed")

    async def login_service(self, req: LoginRequest) -> TokenResponse:
        """
        Login a user based on his/her credentials 
        """
        try:
            # Normalize email
            email = req.email.strip().lower()
            password = req.password

            user = await self.users_repo.get_user_by_email(email)
            
            # Do some checking below to make sure user can log in 

            # Quick note that technically we are gonna raise 401 errors below for every client error because that is what
            # the ValueError Exception in core_logic will do and this should be fine since for login purposes
            # we should throw 401 (Authentication errors) anyway instead of the normal 404 we do for not found 

            if not user:
                # Log specific reason
                print("Login failed: User does not exist")
                # Raise safe message to client
                raise ValueError("Invalid credentials")

            # TODO MAYBE IN FUTURE USE A DUMMY HASH TO FIGHT AGAINST TIMING ATTACK MITIGATION
            # Check password
            if not bcrypt.checkpw(password.encode(), user.password_hash.encode()):
                # Log specific reason
                print("Login failed: Failed to verify password")
                # Raise safe message to client
                raise ValueError("Invalid credentials")

            if not user.is_active:
                # Log specific reason
                print("Login failed: Admin needs to verify account")
                # Raise safe message to client
                raise ValueError("Invalid credentials")

            if user.reset_password:
                # Log specific reason
                print("Login failed: Wait to hear from Admin to give temporary password")
                # Raise safe message to client
                raise ValueError("Invalid credentials")

            jwt_token = create_login_jwt(user.id, user.session_version) 
            return TokenResponse(access_token=jwt_token)
        except ValueError:
            # Reraise ValueError to separate Exception message to user
            # e.g If we got rid of this except and just kept Exception with a regular raise, the user would see the
            #     the specific message and we don't want that
            raise 
        except Exception as e:
            # Log specific reason
            print(f"Unexpected login error: {str(e)}")
            # Raise safe message to client
            raise Exception("Failed to login user")

def generate_secure_temp_password() -> str:
    """
    Generates a secure temporary password
    """
    # Define alphabet (letters, digits, symbols)
    alphabet = string.ascii_letters + string.digits + string.punctuation

    # Generate a 20-character secure password
    password = ''.join(secrets.choice(alphabet) for _ in range(20))

    return password 

def hash_password(password: str) -> str:
    """
    Hashes and salts the password
    """
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def create_login_jwt(user_id: UUID, session_version: int) -> str:
    """
    Creates a JWT token used for logging in
    """
    try:
        payload = { 
            "sub": str(user_id),
            "exp": datetime.datetime.now(datetime.timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.datetime.now(datetime.timezone.utc),
            "session_version": session_version
        }
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    except Exception:
        print("Failed to generate JWT token for logging in") 
        raise

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    session: AsyncSession = Depends(request_db_session)
) -> Users:
    """ Get's the current user from JWT token """
    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload['sub']
        current_session_version = payload['session_version']
        user = await get_required_user_by_id(session, user_id)
        if user.session_version != current_session_version:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        # User is already logged in at this point, so we throw 403 Foridden errors instead of 401 error
        # and we check against is_active and reset_password because a user could hold a valid JWT that was issued 
        # before their account became inactive or reset_password became True
        if not user.is_active:
            raise HTTPException(status_code=403, detail="Admin needs to verify your account")
        if user.reset_password:
            raise HTTPException(status_code=403, detail="Wait to hear from Admin to give temporary password")

        return user
    except ValueError:
        # Used if get_required_user_by_id returns a ValueError because the user
        # did not exist and also we do 401 because we don't want to reveal if
        # the user exists or not
        raise HTTPException(status_code=401, detail="Invalid credentials")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
def get_admin_user(
    user=Depends(get_current_user)) -> Users:
    """ Get's the Admin user from JWT token """

    if user.role != RoleEnum.ADMIN.value:
        raise HTTPException(status_code=403, detail="Admin privileges required")

    return user
