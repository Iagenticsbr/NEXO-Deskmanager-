#!/usr/bin/env python3
"""Aplica a identidade IAgentics (brand kit oficial do Drive) sobre tokens.css e components.css.
Idempotente por substituição textual; rode uma vez (mantido como registro das decisões de design)."""
import re, os
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
def rd(p): return open(os.path.join(SRC, p), encoding="utf-8").read()
def wr(p, s): open(os.path.join(SRC, p), "w", encoding="utf-8").write(s)

t = rd("shared/tokens.css")
light_new = '''  /* marca IAgentics (brand kit oficial): #55AFED #6693F8 #6C66F3 #6020EE #8426EA #7607E8 | escuro #131723 | claro #F8F8F8 | fonte Manrope */
  --brand:#6020EE; --brand-ink:#4B14C4; --brand-2:#6693F8; --sky:#55AFED; --violet:#8426EA; --indigo:#6C66F3;
  --brand-soft:rgba(96,32,238,.08); --brand-softer:rgba(96,32,238,.04);
  /* IA: assinatura de tudo que é gerado por IA = gradiente da marca + ícone sparkle */
  --ai:#6C66F3; --ai-2:#5A54E0; --ai-soft:#EFEEFE; --ai-line:#D6D4FA;
  --ai-grad:linear-gradient(120deg,#55AFED 0%,#6C66F3 46%,#8426EA 100%);
  /* superfícies e texto */
  --bg:#F8F8F8; --surface:#FFFFFF; --surface-2:#F4F4F7; --surface-3:#ECECF2;
  --ink:#131723; --ink-2:#4B5162; --ink-3:#6B7080; --ink-inv:#FFFFFF;
  --night:#131723;
  --line:rgba(19,23,35,.09); --line-2:rgba(19,23,35,.05); --line-strong:rgba(19,23,35,.20);
  --overlay:rgba(19,23,35,.50);
  /* estados: pastéis dessaturados (fundo suave + texto escuro do mesmo matiz) */
  --ok:#2A6B3B;   --ok-soft:#EAF3EC;   --ok-line:#C6DECB;
  --warn:#8A5A00; --warn-soft:#FBF3DB; --warn-line:#EBD9A0;
  --err:#B42318;  --err-soft:#FDEBEC;  --err-line:#F3C4C0;
  --info:#3556C8; --info-soft:#E8EEFD; --info-line:#C3D1F8;
'''
t = re.sub(r"  /\* marca \*/.*?--info:#0062FF; --info-soft:#E6F0FF; --info-line:#BBD5FF;\n", lambda m: light_new, t, flags=re.S)
t = t.replace("--font:'Hanken Grotesk',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;",
              "--font:'Manrope',system-ui,-apple-system,'Segoe UI',Roboto,Arial,sans-serif;\n  --mono:ui-monospace,'SF Mono','Cascadia Mono',Menlo,Consolas,monospace;")
t = t.replace("--r-xs:6px; --r-sm:8px; --r-md:12px; --r-lg:16px; --r-xl:24px; --r-full:999px;",
              "--r-xs:4px; --r-sm:6px; --r-md:8px; --r-lg:12px; --r-xl:16px; --r-full:999px;")
t = re.sub(r"  --sh-sm:.*?--ring:0 0 0 3px rgba\(2,55,255,\.18\);",
           "  --sh-sm:0 1px 1px rgba(19,23,35,.03);\n  --sh-md:0 1px 2px rgba(19,23,35,.03);\n  --sh-lg:0 16px 48px rgba(19,23,35,.10);\n  --ring:0 0 0 3px rgba(96,32,238,.20);", t, flags=re.S)
t = t.replace("--ease:cubic-bezier(.2,.7,.2,1);", "--ease:cubic-bezier(.32,.72,0,1); --ease-out:cubic-bezier(.16,1,.3,1);")
dark = '''--brand:#8B5CF6; --brand-ink:#A78BFA; --brand-2:#7FA3FF; --sky:#55AFED;
  --brand-soft:rgba(139,92,246,.18); --brand-softer:rgba(139,92,246,.09);
  --ai:#8F8AF7; --ai-2:#A6A2FA; --ai-soft:#1D1B3D; --ai-line:#3A3778;
  --bg:#0E111B; --surface:#161A27; --surface-2:#121623; --surface-3:#1E2334;
  --ink:#EDEFF6; --ink-2:#B3B8CA; --ink-3:#8A90A6; --ink-inv:#131723; --night:#0A0D15;
  --line:rgba(200,206,230,.12); --line-2:rgba(200,206,230,.07); --line-strong:rgba(200,206,230,.28);
  --overlay:rgba(4,6,12,.72);
  --ok:#6FD08A;   --ok-soft:#12261A;   --ok-line:#245B36;
  --warn:#F0B84A; --warn-soft:#2A2109; --warn-line:#5A4517;
  --err:#FF8A80;  --err-soft:#2E1212;  --err-line:#6A2A26;
  --info:#8FB0FF; --info-soft:#141D3D; --info-line:#2B418F;
  --sh-md:0 1px 2px rgba(0,0,0,.3); --sh-lg:0 16px 48px rgba(0,0,0,.55);
  --ring:0 0 0 3px rgba(167,139,250,.38);'''
dark_block = re.compile(r"--brand:#5B7CFF;.*?--ring:0 0 0 3px rgba\(122,150,255,\.35\);", re.S)
t = dark_block.sub(lambda m: dark, t)
wr("shared/tokens.css", t)

c = rd("shared/components.css")
def R(a, b):
    global c
    if a not in c:
        print("AVISO: trecho não encontrado:", a[:70])
    c = c.replace(a, b)
R(".nx-i{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}",
  ".nx-i{width:18px;height:18px;flex:none;fill:currentColor}")
R(".nx-btn:hover:not(:disabled){background:var(--brand-ink);box-shadow:0 4px 14px rgba(2,55,255,.28)}",
  ".nx-btn:hover:not(:disabled){background:var(--brand-ink)}")
R(".nx-btn.ai{background:var(--ai);color:#fff}.nx-btn.ai:hover:not(:disabled){background:var(--ai-2);box-shadow:0 4px 14px rgba(107,63,208,.32)}",
  ".nx-btn.ai{background:var(--ai-grad);color:#fff;border-color:transparent}.nx-btn.ai:hover:not(:disabled){filter:brightness(.94);background:var(--ai-grad)}")
R("transition:background var(--t),box-shadow var(--t),transform var(--t-fast),border-color var(--t)}",
  "letter-spacing:-.005em;transition:background var(--t) var(--ease),transform var(--t-fast) var(--ease),border-color var(--t) var(--ease),filter var(--t)}")
R(".nx-btn:active:not(:disabled){transform:translateY(1px)}", ".nx-btn:active:not(:disabled){transform:scale(.98)}")
R(".nx-btn.secondary{background:var(--surface);color:var(--brand);border-color:var(--sky)}",
  ".nx-btn.secondary{background:var(--surface);color:var(--brand);border-color:var(--line-strong)}")
R(".nx-btn.secondary:hover:not(:disabled){background:var(--brand-soft);box-shadow:none}",
  ".nx-btn.secondary:hover:not(:disabled){background:var(--brand-soft);border-color:var(--brand)}")
R("h1,h2,h3,h4,p,ul,ol,dl,dd,figure{margin:0;padding:0}", "h1,h2,h3,h4,p,ul,ol,dl,dd,figure{margin:0;padding:0}\nh1,h2,h3{letter-spacing:-.02em}")
R(".tnum{font-variant-numeric:tabular-nums}", ".tnum{font-variant-numeric:tabular-nums}\n.nx-mono{font-family:var(--mono);font-size:.92em;letter-spacing:0}")
R("background:color-mix(in srgb,var(--surface) 86%,transparent);backdrop-filter:saturate(180%) blur(14px)",
  "background:color-mix(in srgb,var(--surface) 88%,transparent);backdrop-filter:saturate(160%) blur(12px)")
R(".nx-logo-chip{display:inline-flex;align-items:center;background:var(--night);padding:5px 10px;border-radius:var(--r-sm)}\n.nx-logo-chip img{height:20px;width:auto}",
  ".nx-brand{display:inline-flex;align-items:center;gap:10px;color:var(--ink);font-weight:800;letter-spacing:-.02em;font-size:var(--fs-base)}\n.nx-brand svg{width:26px;height:auto}\n.nx-brand .sep{width:1px;height:18px;background:var(--line-strong)}\n.nx-brand .prod{font-weight:600;color:var(--ink-2);letter-spacing:-.01em}")
R("animation:nx-pulse 1.8s ease-in-out infinite}", "animation:nx-pulse 2.4s var(--ease) infinite}")
R(".nx-eyebrow{font-size:var(--fs-xs);font-weight:700;letter-spacing:.14em;", ".nx-eyebrow{font-size:var(--fs-2xs);font-weight:700;letter-spacing:.16em;")
R(".nx-head h1{font-size:clamp(24px,3vw,var(--fs-3xl));font-weight:600;letter-spacing:-.02em;line-height:var(--lh-tight);margin:6px 0 8px}",
  ".nx-head h1{font-size:clamp(26px,3vw,var(--fs-3xl));font-weight:700;letter-spacing:-.035em;line-height:1.1;margin:8px 0 10px}")
R(".nx-card-head h2,.nx-card-head h3{font-size:var(--fs-lg);font-weight:600;letter-spacing:-.01em}",
  ".nx-card-head h2,.nx-card-head h3{font-size:var(--fs-lg);font-weight:700;letter-spacing:-.02em}")
R("font-size:var(--fs-xs);font-weight:600;line-height:1.4;white-space:nowrap;background:var(--surface-3);color:var(--ink-2)}",
  "font-size:var(--fs-xs);font-weight:700;letter-spacing:.01em;line-height:1.4;white-space:nowrap;background:var(--surface-3);color:var(--ink-2)}")
R(".nx-badge.ai{background:var(--ai-soft);color:var(--ai)}", ".nx-badge.ai{background:var(--ai-soft);color:var(--ai-2);box-shadow:inset 0 0 0 1px var(--ai-line)}")
R("box-shadow:var(--sh-lg);animation:nx-in var(--t-slow) var(--ease)}\n.nx-dialog.wide", "border:1px solid var(--line);box-shadow:var(--sh-lg);animation:nx-in var(--t-slow) var(--ease-out)}\n.nx-dialog.wide")
R("@keyframes nx-in{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}",
  "@keyframes nx-in{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}\n/* entrada escalonada: class=\"nx-reveal\" style=\"--i:2\" (só transform/opacity) */\n.nx-reveal{animation:nx-in .6s var(--ease-out) both;animation-delay:calc(var(--i,0)*60ms)}")
R("background:var(--overlay);backdrop-filter:blur(3px);overflow-y:auto}", "background:var(--overlay);overflow-y:auto}")
R("box-shadow:var(--sh-lg);animation:nx-in var(--t) var(--ease)}\n.nx-toast .nx-i", "box-shadow:var(--sh-lg);animation:nx-in var(--t-slow) var(--ease-out)}\n.nx-toast .nx-i")
R(".nx-kpi .v{font-size:28px;font-weight:600;letter-spacing:-.02em;", ".nx-kpi .v{font-size:30px;font-weight:700;letter-spacing:-.035em;")
R(".nx-msg.user{align-self:flex-end;background:var(--brand);color:#fff;border-bottom-right-radius:4px}",
  ".nx-msg.user{align-self:flex-end;background:var(--ink);color:var(--ink-inv);border-bottom-right-radius:4px}")
R("background:var(--brand);box-shadow:0 0 0 3px var(--surface)}\n.nx-timeline .when",
  "background:var(--surface);border:2px solid var(--brand);box-shadow:0 0 0 3px var(--surface)}\n.nx-timeline .when")
c += '''
/* ---------- marca / IA ---------- */
.nx-ai-mark{display:inline-flex;align-items:center;gap:6px;font-size:var(--fs-xs);font-weight:700;color:var(--ai-2)}
.nx-ai-border{position:relative;border-radius:var(--r-lg);background:var(--surface)}
.nx-ai-border::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;background:var(--ai-grad);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;pointer-events:none}
kbd{font-family:var(--mono);font-size:var(--fs-xs);background:var(--surface-2);border:1px solid var(--line);border-bottom-width:2px;border-radius:var(--r-xs);padding:1px 6px;color:var(--ink-2)}
'''
wr("shared/components.css", c)
print("ok")
