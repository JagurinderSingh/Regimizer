"""Aurora design tokens (dark and light). Moved verbatim from app.py; every UI colour resolves to one of these."""

# Every colour in the UI resolves to one of these (exposed as CSS custom properties:
# bg_base -> --bg-base).
THEME_TOKENS = {
    "dark": {
        "bg_base": "#09090C",
        "bg_elevated": "#111116",
        "bg_surface": "#18181F",
        "bg_input": "#0C0C10",
        "border_subtle": "#2A2C38",
        "border_active": "#383A47",
        "text_primary": "#F5F5F8",
        "text_secondary": "#C3C4D1",
        "text_muted": "#A8A9BA",
        "text_inverse": "#FFFFFF",
        "accent_primary": "#8B5CF6",
        "accent_primary_hover": "#7C3AED",
        "accent_secondary": "#D946EF",
        "accent_text": "#C4B5FD",
        "accent_gradient": "linear-gradient(135deg, #8B5CF6 0%, #D946EF 100%)",
        "success": "#22C55E",
        "danger": "#F43F5E",
        "warning": "#F59E0B",
        # Text-safe status colours (pill labels) and how much of a chip's own colour its label keeps.
        "success_text": "#4ADE80",
        "danger_text": "#FB7185",
        "chip_mix": "60%",
        "track": "rgba(255, 255, 255, 0.08)",
        "page_bg": (
            "radial-gradient(1100px 560px at 88% -12%, rgba(139, 92, 246, 0.24), transparent 62%), "
            "radial-gradient(800px 480px at -6% -8%, rgba(217, 70, 239, 0.13), transparent 60%), "
            "#09090C"
        ),
        "card_sheen": "radial-gradient(540px 220px at 0% 0%, rgba(139, 92, 246, 0.10), transparent 70%)",
        "shadow_card": "inset 0 1px 0 rgba(255, 255, 255, 0.04), 0 18px 40px -20px rgba(0, 0, 0, 0.7)",
        "shadow_pop": "0 24px 56px -12px rgba(0, 0, 0, 0.75)",
        "btn_shadow": "0 10px 28px -8px rgba(139, 92, 246, 0.70)",
        # "Download ZIP" pill: diagonal fill, periwinkle -> magenta ring, soft glow.
        "dl_fill": "linear-gradient(135deg, #4833C9 0%, #4528A6 50%, #411B78 100%)",
        "dl_ring": "linear-gradient(100deg, #C9C4FB 0%, #BEB2F6 28%, #D077F3 58%, #E85AF5 100%)",
        "dl_glow": "0 0 0 1.5px rgba(5, 5, 10, 0.70)",
        "kpi_glow": "17%",
        "arc_glow": "28%",
    },
    "light": {
        "bg_base": "#F3F4F8",
        "bg_elevated": "#FFFFFF",
        "bg_surface": "#F6F6FB",
        "bg_input": "#FFFFFF",
        "border_subtle": "#DDDFE9",
        "border_active": "#CFD2DE",
        "text_primary": "#0E0F1A",
        "text_secondary": "#3F4259",
        "text_muted": "#5C607A",
        "text_inverse": "#FFFFFF",
        "accent_primary": "#6C5CE7",
        "accent_primary_hover": "#5848D6",
        "accent_secondary": "#A24BE8",
        "accent_text": "#5B4BD6",
        "accent_gradient": "linear-gradient(135deg, #6C5CE7 0%, #A24BE8 100%)",
        "success": "#16A34A",
        "danger": "#E11D48",
        "warning": "#D97706",
        "success_text": "#166534",
        "danger_text": "#BE123C",
        "chip_mix": "45%",
        "track": "rgba(16, 18, 40, 0.07)",
        "page_bg": (
            "radial-gradient(1000px 520px at 90% -14%, rgba(108, 92, 231, 0.14), transparent 62%), "
            "radial-gradient(760px 440px at -6% -10%, rgba(162, 75, 232, 0.08), transparent 60%), "
            "#F3F4F8"
        ),
        "card_sheen": "none",
        "shadow_card": "0 1px 2px rgba(16, 18, 40, 0.04), 0 12px 30px -14px rgba(16, 18, 40, 0.12)",
        "shadow_pop": "0 20px 50px -12px rgba(16, 18, 40, 0.24)",
        "btn_shadow": "0 10px 22px -8px rgba(108, 92, 231, 0.55)",
        "dl_fill": "linear-gradient(135deg, #5B48E0 0%, #5236C2 50%, #4A2A9E 100%)",
        "dl_ring": "linear-gradient(100deg, #B9B1FF 0%, #A99BF5 30%, #C06CF0 62%, #D946EF 100%)",
        "dl_glow": "0 6px 16px -10px rgba(108, 92, 231, 0.40)",
        "kpi_glow": "10%",
        "arc_glow": "25%",
    },
}

_FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');"
)
