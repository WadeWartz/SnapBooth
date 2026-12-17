"""
API dependency helpers — re-exported from app.core.deps for backward compatibility.

Provides:
  - get_current_user  : Validates Bearer access token → User (host or admin)
  - require_host      : Guard for host/admin role
  - require_admin     : Guard for admin-only role
"""

from app.core.deps import (  # noqa: F401
    get_current_user,
    require_host,
    require_admin,
    require_guest,
    bearer_scheme,
)
