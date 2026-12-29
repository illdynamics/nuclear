"""Host rendering adapters. No command execution or repair actions."""
from dataclasses import dataclass
from html import escape
from typing import Protocol
from .safe import require


@dataclass(frozen=True)
class Screen:
    usb: str = 'unknown'
    storage: str = 'unknown'
    battery: str = 'unknown'
    shortcut: bool = False
    focus: int = 0

    def entries(self):
        rows = [('System overview', 'Battery · '+self.battery),
                ('Hardware checks', 'Storage · '+self.storage)]
        if self.usb != 'unavailable':
            rows.append(('USB diagnostics', 'USB · '+self.usb+' · Data link unverified'))
        rows.extend([('Repair locked','Read-only session. No repair actions.'),
                     ('Exit options','Return to verified menu · unavailable in preview')])
        require(type(self.focus) is int and 0 <= self.focus < len(rows), 'focus')
        return rows

    def navigate(self, key):
        from dataclasses import replace
        delta = {'Up':-1,'VolumeUp':-1,'Down':1,'VolumeDown':1}
        require(key in delta, 'unsupported key')
        return replace(self, focus=(self.focus+delta[key]) % len(self.entries()))


class Renderer(Protocol):
    def __call__(self, screen: Screen) -> str: ...


def text(screen):
    rows = screen.entries()
    return '\n'.join(['NUXEL DOCTOR · SIMULATED · READ ONLY'] +
                     [('> ' if i == screen.focus else '  ')+r[0] for i,r in enumerate(rows)] +
                     [rows[screen.focus][1]])


def html(screen, mascot=True):
    rows = screen.entries()
    buttons = ''.join(f'<button data-status="{escape(detail)}" tabindex="{0 if i==screen.focus else -1}">'
                      f'{i+1:02}　{escape(title)}</button>' for i,(title,detail) in enumerate(rows))
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nuxel Doctor · Simulated</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#00131d;color:#e5feff;font:1rem system-ui}
main{width:min(100%,29rem);margin:auto;text-align:center;padding:1.2rem}
h1{font-size:clamp(1.7rem,8vw,2.7rem);margin:.35rem 0;color:#3bf9fc}
strong,b,footer{color:#ffcb54}header{letter-spacing:.12em;font-size:.86rem}
img{display:block;width:8rem;height:8rem;object-fit:contain;margin:1rem auto;border-radius:20%}
button,output{display:block;width:100%;border:1px solid #23cbdc;border-radius:.65rem;
padding:.75rem 1rem;margin:.62rem 0;color:inherit;background:#022431;text-align:left;
font:600 1.08rem system-ui}button:focus{outline:3px solid #54ffff;background:#03525e}
output{border-color:#ffcb54;text-align:center;min-height:4rem;font-size:1rem}
footer{font-size:.92rem}p{overflow-wrap:anywhere}
</style><main><header>NUCLEAR　/　RECOVERY　0.2</header>
<h1>NUXEL <strong>DOCTOR</strong></h1><b>SIMULATED　·　READ ONLY</b>""" + (
        '<img src="../doctor/nuxel-doctor-logo.jpg" alt="Doctor mascot">' if mascot else '') + (
        '<p>USB '+escape(screen.usb)+'　·　Storage '+escape(screen.storage)+'</p>'+buttons+
        '<output aria-live="polite">'+escape(rows[screen.focus][1])+'</output><footer>'+
        ('Boot menu shortcut · Tap VOL UP twice<br>' if screen.shortcut else '')+
        """Arrow keys to move · Enter to inspect</footer></main>
<script>
const buttons=[...document.querySelectorAll('button')],out=document.querySelector('output');
function inspect(b){out.textContent=b.dataset.status}
for(const b of buttons){
 b.onfocus=()=>{buttons.forEach(x=>x.tabIndex=x===b?0:-1);inspect(b)};
 b.onclick=()=>{b.focus();inspect(b)};
 b.onkeydown=e=>{
  const delta={ArrowDown:1,ArrowUp:-1,AudioVolumeUp:-1,AudioVolumeDown:1}[e.key];
  if(delta){e.preventDefault();buttons[(buttons.indexOf(b)+delta+buttons.length)%buttons.length].focus()}
 };
}
buttons.find(b=>b.tabIndex===0).focus();
</script></html>""")


DEMO = Screen('offline','unknown','unknown',True)
