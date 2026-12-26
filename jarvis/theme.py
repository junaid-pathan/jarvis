BG = "#0e1016"
CARD = "#161922"
CARD_HI = "#1c202b"
BORDER = "#262b38"
TEXT = "#eceef5"
MUTED = "#8a90a3"
ACCENT = "#7c5cff"
ACCENT2 = "#22d3ee"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#f87171"

QSS = f"""
QLabel {{ color: {TEXT}; font-family: 'Segoe UI'; background: transparent; }}
#panel {{ background: {BG}; border: 1px solid {BORDER}; border-radius: 20px; }}
#greet {{ font-size: 17px; font-weight: 600; }}
#status {{ color: {MUTED}; font-size: 11px; }}
#section {{ color: {MUTED}; font-size: 10px; font-weight: 600; letter-spacing: 1px; }}
#hero {{ background: {CARD_HI}; border: 1px solid {BORDER}; border-radius: 14px; }}
#herotitle {{ font-size: 14px; font-weight: 600; }}
#row {{ background: {CARD}; border-radius: 10px; }}
#rowtitle {{ font-size: 12px; }}
#chip {{ color: {MUTED}; font-size: 10px; background: #20242f; border-radius: 6px; padding: 1px 6px; }}
#bubble {{ background: #1b1740; border: 1px solid #3a2f8f; border-radius: 12px; color: #cfc6ff; padding: 8px 10px; font-size: 12px; }}
#empty {{ color: {MUTED}; font-size: 12px; }}
QPushButton {{ background: #232734; color: #cfd3e0; border: none; border-radius: 8px; padding: 5px 10px;
               font-family: 'Segoe UI'; font-size: 11px; }}
QPushButton:hover {{ background: #2f3548; }}
#done {{ background: {GREEN}; color: #06251a; font-weight: 600; }}
#done:hover {{ background: #4ade9f; }}
#close {{ background: transparent; color: {MUTED}; font-size: 16px; padding: 0 6px; }}
#close:hover {{ color: {TEXT}; }}
#send {{ background: {ACCENT}; color: white; font-weight: 600; }}
#send:hover {{ background: #8f74ff; }}
QLineEdit {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; color: {TEXT};
             padding: 7px 10px; font-family: 'Segoe UI'; font-size: 12px; }}
QLineEdit:focus {{ border: 1px solid {ACCENT}; }}
"""
