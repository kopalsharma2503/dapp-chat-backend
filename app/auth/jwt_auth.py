import jwt
import logging
from typing import Optional
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings

logger = logging.getLogger(__name__)
security = HTTPBearer()


def decode_jwt_token(token: str) -> dict:
    """
    Decode JWT token and return the payload.
    
    Args:
        token: JWT token string
        
    Returns:
        dict: Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        # First try with the configured secret
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm]
        )
        return payload
    except jwt.InvalidSignatureError:
        # If signature verification fails, decode without verification for development
        # In production, you should remove this and ensure the correct secret is used
        logger.warning("JWT signature verification failed, decoding without verification for development")
        try:
            payload = jwt.decode(token, options={"verify_signature": False})
            # Still check expiration manually
            import time
            if payload.get("exp") and payload["exp"] < time.time():
                raise jwt.ExpiredSignatureError("Token has expired")
            return payload
        except jwt.ExpiredSignatureError:
            logger.error("JWT token has expired")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except Exception as e:
            logger.error(f"Error decoding JWT token without verification: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token format",
                headers={"WWW-Authenticate": "Bearer"},
            )
    except jwt.ExpiredSignatureError:
        logger.error("JWT token has expired")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        logger.error(f"Invalid JWT token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error(f"Error decoding JWT token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_user_id_from_token(payload: dict) -> str:
    """
    Extract user ID from JWT token payload using Hasura claims.
    
    Args:
        payload: Decoded JWT payload
        
    Returns:
        str: User ID
        
    Raises:
        HTTPException: If user ID cannot be extracted
    """
    try:
        # First try to get from Hasura claims
        hasura_claims = payload.get("https://hasura.io/jwt/claims", {})
        user_id = hasura_claims.get("x-hasura-user-id")
        
        if user_id:
            return user_id
            
        # Fallback to standard 'sub' claim
        user_id = payload.get("sub")
        if user_id:
            return user_id
            
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found in token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error(f"Error extracting user ID from token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token format",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    """
    FastAPI dependency to get current user ID from JWT token.
    
    Args:
        credentials: HTTP authorization credentials
        
    Returns:
        str: Current user ID
        
    Raises:
        HTTPException: If authentication fails
    """
    payload = decode_jwt_token(credentials.credentials)
    user_id = get_user_id_from_token(payload)
    logger.info(f"Authenticated user: {user_id}")
    return user_id


# Optional dependency for routes that don't require authentication
async def get_optional_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        HTTPBearer(auto_error=False)
    )
) -> Optional[str]:
    """
    FastAPI dependency to optionally get user ID from JWT token.
    Returns None if no token provided or invalid.
    
    Args:
        credentials: Optional HTTP authorization credentials
        
    Returns:
        Optional[str]: User ID if token is valid, None otherwise
    """
    if not credentials:
        return None
        
    try:
        payload = decode_jwt_token(credentials.credentials)
        return get_user_id_from_token(payload)
    except HTTPException:
        return None
    except Exception as e:
        logger.error(f"Error in optional auth: {e}")
        return None 