# ============================================================
# VIP_X_OFFICIAL YouTube Download API + Telegram Bot
# Developer / Owner / Creator : @VIP_X_OFFICIAL
# Hashtag                     : #VIP_X_OFFICIAL
# License                     : MIT
# ============================================================

import pytz
from datetime import datetime
from typing import Optional
import config

IST = pytz.timezone(config.TIMEZONE)

def now_ist() -> datetime:
    """Get current time localized in IST."""
    return datetime.now(IST)

def draw_progress_bar(current: int, total: int, width: int = 10) -> str:
    """Generate an aesthetic text progress bar."""
    if total <= 0:
        return "♾️ Unlimited"
    
    bounded_current = max(0, min(current, total))
    percent = (current / total) * 100 if total > 0 else 0
    
    filled_blocks = int(round((bounded_current / total) * width))
    empty_blocks = width - filled_blocks
    
    bar = "█" * filled_blocks + "░" * empty_blocks
    return f"<code>[{bar}]</code> {current:,}/{total:,} ({percent:.0f}%)"

def format_time_left(expires_at_iso: Optional[str]) -> str:
    """Format time difference in a readable countdown."""
    if not expires_at_iso:
        return "Never expires ♾️"
    
    try:
        exp = datetime.fromisoformat(expires_at_iso)
        if exp.tzinfo is None:
            exp = IST.localize(exp)
            
        now = now_ist()
        if now > exp:
            return "Expired ❌"
            
        diff = exp - now
        days = diff.days
        hours = diff.seconds // 3600
        minutes = (diff.seconds % 3600) // 60
        
        parts = []
        if days > 0:
            parts.append(f"{days} day{'s' if days > 1 else ''}")
        if hours > 0:
            parts.append(f"{hours} hour{'s' if hours > 1 else ''}")
        if days == 0 and hours == 0 and minutes > 0:
            parts.append(f"{minutes} minute{'s' if minutes > 1 else ''}")
        if not parts:
            return "Expires very soon ⚠️"
            
        return f"Expires in {', '.join(parts)}"
    except Exception:
        return "Unknown"

def clean_date_str(iso_str: Optional[str]) -> str:
    """Convert ISO IST date to a human readable format."""
    if not iso_str:
        return "N/A"
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return iso_str