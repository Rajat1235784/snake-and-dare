# snake_and_dare_ap.py
# Updated: unvisited dare tiles get a distinct warm accent color so skipped dares are visible.
# (All other features preserved: clickable tiles, done list, modals, 2..6 dice validation, 80/100 popups.)
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import random, uuid, threading, time, webbrowser, os, sys, traceback, logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger("snake_and_dare")

app = Flask(__name__)
CORS(app)

BOARD_SIZE = 100
AUTO_OPEN_BROWSER = True
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 5000))


# Use your updated dare lists (unchanged)
DARES_CAT1 = [
    "Hug Your Partner",
    "Give a Forehead Kiss to Your Partner",
    "Give a Cheek Kiss to Your Partner",
    "Give a Kiss on Your Partner Hand",
    "Make Eye Contact for 1 Minute Without Talking",
    "Dance with Your Partner on a Romantic Song",
    "Rub Your Nose Against Your Partner Nose",
    "Hug Your Partner from Behind",
    "Give Your Partner a Back Massage",
    "Give Your Partner a Shoulder Massage",
    "Bite on Your Partner Cheeks",
    "Squise the Hip of Your Partner While Hugging",
    "Kiss Your Partner Earlobs While Slow Warn Breathing on Near Your Partner Earlob",
    "Give a Normal Lip Kiss to Your Partner",
    "Seduce Your Partner",
    "Perform no Kiss Challange for 1min",
    "Pore Some Water on Your Body",
    "Transfer Some Water from Your Mouth to Your Partner Mouth",
    "Tounge Kiss",
    "Squiss Your Partner Thies"
]
DARES_CAT2 = [
    "Make a SHEJAT Kiss with Your Partner",
    "Press/Lick/Bite on Right Boob/Tits of Your Partner",
    "Press/Lick/Bite on Left Boob/Tits of Your Partner",
    "Press/Lick/Bite on Boob/Tits of Your Partner",
    "Kiss/Lick/Suck/Bite to Your Partner Chest",
    "Kiss/Lick/Suck/Bite to Your Partner Back",
    "Remove Your Upper Body Clothes",
    "Remove Your Lower Body Clothes",
    "Lick/Kiss on your Partner Belly/Stomach",
    "Give a Neck Kiss/Lick to your Partner",
    "Gently Pull Hair of Your Partner and Kiss on Neck of Your Partner",
    "Perform Lick+Hard Suck on your Partner Shoulders",
    "Your Partner try to Kiss you seductively, but you have to resist",
    "Remove All Cloth of Your by Own",
    "If Lower Body Clothes of Then Kiss/Lick/Suck/Bite to Your Partner Thies, Else Remove Your Partner Lower Body Clothes",
    "Tie Your Partner and Slap on his/her Back",
    "Remove your Partner Cloth, Place him/her Against the Wall and Do What Ever You Want(Expect Private Part)",
    "Touch Your Partner Private Part If Clothes are Still on Else SHEJAT Kiss",
    "Lick/Bite/Suck Your Partner Bum, If Clothes are off, Else Hard Press",
    "Lick Your Partner Belly Button",
    "Remove your partner's upper body cloths then kiss or lick on partner's armpit",
    "Lick your partner's fingers",
    "Remove your partner's lower clothes then lick/kiss your partner's legs",
    "Apply some ice on your partner's body",
    "Apply chocolate on your partner's body and do whatever do you want",
    "Tie your partner's hands and do whatever do you want",
    "Blindfold your partner's and apply ice on his/her body",
    "Tie your partner and apply ice on his/her body",
    "Remove your partner's cloths",
    "Push your partner on the bed give him a shejat kiss while lying on him",
    "Watch a porn video with your partner",
    "Dance for your partner on a sexy song",
    "Apply honey on your own body and your partner wiped it of by licking",
    "Make some sexy posses for your partner",
    "Your Partner perform one task of your Choice(expect cloths removal)"
]
DARES_CAT3 = [
    "Gently Touch your Partner Private Part",
    "Lick Your Partner Private Part",
    "Kiss Your Partner Private Part",
    "Gently Masturbate Yourself in front of your Partner",
    "If Male then do fingering your partner or if female then give a blowjob",
    "Suck Your Partner Private Part",
    "Position 69",
    "Lick/Kiss/Suck Your Partner Private Part in Standing Position",
    "Lick/Kiss/Suck Your Partner Private Part in Sitting Position"
]

GAMES = {}
GAMES_LOCK = threading.Lock()

def generate_dares_mapping():
    mapping = {}

    # ranges
    cat1_range = list(range(1, 31))
    cat2_range = list(range(31, 80))   # 31–79
    cat3_range = list(range(81, 100))  # 81–99

    # shuffle dares INSIDE each category (this is the key change)
    cat1_dares = random.sample(DARES_CAT1, len(DARES_CAT1))
    cat2_dares = random.sample(DARES_CAT2, len(DARES_CAT2))
    cat3_dares = random.sample(DARES_CAT3, len(DARES_CAT3))

    # random positions
    cat1_slots = random.sample(cat1_range, min(len(cat1_dares), len(cat1_range)))
    cat2_slots = random.sample(cat2_range, min(len(cat2_dares), len(cat2_range)))
    cat3_slots = random.sample(cat3_range, min(len(cat3_dares), len(cat3_range)))

    # assign shuffled dares to shuffled positions
    for pos, dare in zip(sorted(cat1_slots), cat1_dares):
        mapping[pos] = dare

    for pos, dare in zip(sorted(cat2_slots), cat2_dares):
        mapping[pos] = dare

    for pos, dare in zip(sorted(cat3_slots), cat3_dares):
        mapping[pos] = dare

    return mapping

class Game:
    def __init__(self, p1, p2, dice_max=6):
        self.id = str(uuid.uuid4())
        self.players = [str(p1), str(p2)]
        self.current_idx = random.choice([0,1])
        self.positions = [0,0]
        self.all_dares = generate_dares_mapping()
        self.dares = dict(self.all_dares)
        self.visited_dares = {}
        self.history = []
        self.winner = None
        self.small_dice = [False, False]
        self.reached80_once = [False, False]
        try:
            self.dice_max = int(dice_max) if dice_max and int(dice_max) >= 1 else 6
        except Exception:
            self.dice_max = 6

    def roll(self):
        if self.winner:
            return None
        idx = self.current_idx
        current_pos = self.positions[idx]
        dice = random.randint(1, 3) if self.small_dice[idx] else random.randint(1, self.dice_max)
        target = current_pos + dice
        if current_pos < 80 and target > 80:
            target = 80
        if target > BOARD_SIZE:
            target = BOARD_SIZE
        self.positions[idx] = target
        reached80_first_time = False
        if target >= 80 and not self.reached80_once[idx]:
            self.reached80_once[idx] = True
            self.small_dice[idx] = True
            reached80_first_time = True
        if target in self.all_dares:
            name = self.players[idx]
            s = self.visited_dares.get(target) or set()
            s.add(name)
            self.visited_dares[target] = s
            if all(p in s for p in self.players) and target in self.dares:
                del self.dares[target]
        move = {
            'player': self.players[idx],
            'dice': dice,
            'position': target,
            'dare': self.all_dares.get(target),
            'player_index': idx,
            'reached80_first_time': reached80_first_time
        }
        if target >= BOARD_SIZE:
            self.positions[idx] = BOARD_SIZE
            self.winner = self.players[idx]
            move['winner'] = self.players[idx]
            move['loser'] = self.players[1 - idx]
        self.history.append(move)
        self.current_idx = 1 - self.current_idx
        return move

    def state(self):
        visited = {str(k): list(v) for k,v in self.visited_dares.items()}
        return {
            'game_id': self.id,
            'players': list(self.players),
            'current_player': self.players[self.current_idx],
            'positions': list(self.positions),
            'winner': self.winner,
            'dares': dict(self.dares),
            'all_dares': dict(self.all_dares),
            'visited_dares': visited,
            'dice_max': int(self.dice_max)
        }

def safe_api(fn):
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as exc:
            tb = traceback.format_exc()
            logger.error("Unhandled exception in %s: %s\n%s", fn.__name__, exc, tb)
            return jsonify({'error': 'internal_server_error', 'message': str(exc)}), 500
    wrapper.__name__ = fn.__name__
    return wrapper

@app.route('/api/start', methods=['POST'])
@safe_api
def api_start():
    data = request.json or {}
    p1 = data.get('player1', 'Player1')
    p2 = data.get('player2', 'Player2')
    dice_max = data.get('dice_max', 6)
    try:
        dice_max = int(dice_max)
        if dice_max < 1:
            raise ValueError()
    except Exception:
        dice_max = 6
    game = Game(p1, p2, dice_max=dice_max)
    with GAMES_LOCK:
        GAMES[game.id] = game
    logger.info("Created game %s players=%s dice_max=%s", game.id, game.players, game.dice_max)
    return jsonify({'game_id': game.id, 'state': game.state()})

@app.route('/api/roll', methods=['POST'])
@safe_api
def api_roll():
    data = request.json or {}
    gid = data.get('game_id')
    if not gid:
        return jsonify({'error': 'game_id required'}), 400
    with GAMES_LOCK:
        game = GAMES.get(gid)
    if not game:
        return jsonify({'error': 'game not found'}), 404
    move = game.roll()
    if move is None:
        return jsonify({'error': 'game already finished', 'winner': game.winner}), 400
    logger.info("Game %s roll: %s", gid, move)
    return jsonify({'move': move, 'state': game.state()})

@app.route('/api/state/<game_id>', methods=['GET'])
@safe_api
def api_state(game_id):
    with GAMES_LOCK:
        game = GAMES.get(game_id)
    if not game:
        return jsonify({'error': 'game not found'}), 404
    return jsonify({'state': game.state(), 'history': list(game.history)})

@app.route('/api/reset', methods=['POST'])
@safe_api
def api_reset():
    data = request.json or {}
    gid = data.get('game_id')
    if not gid:
        return jsonify({'error': 'game_id required'}), 400
    with GAMES_LOCK:
        old = GAMES.get(gid)
        if not old:
            return jsonify({'error': 'game not found'}, 404)
        new = Game(old.players[0], old.players[1], dice_max=old.dice_max)
        GAMES[new.id] = new
        del GAMES[gid]
    logger.info("Reset game %s -> %s", gid, new.id)
    return jsonify({'new_game_id': new.id, 'state': new.state()})

# Frontend HTML + JS (embedded) with updated unvisited tile colour
INDEX_HTML = r"""
<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<title>Snake & Dare — Couple Game</title>
<style>
:root{
  --bg:#0f1724; --panel:#0b1220; --muted:#94a3b8; --accent1:#e44a4a; --accent2:#2f9cff;
  --accent1-dark:#b93a3a; --accent2-dark:#1f78d6;
  --card:#0b1220; --cell-border:#1f2937; --text:#e6eef8;
  --start-bg:#28a745; --start-bg-dark:#218838; --reset-bg:#5ec27a;
}
/* light theme variables remain the same as earlier */
.light{--bg:#f3f7fb;--panel:#fff;--muted:#6b7280;--accent1:#e75656;--accent2:#2f9cff;--card:#fff;--cell-border:#eef2f6;--text:#0b1220}
*{box-sizing:border-box}
body{font-family:Inter,Arial,sans-serif;margin:0;background:var(--bg);color:var(--text);padding:20px}
#layout{display:grid;grid-template-columns:640px 420px 360px;gap:20px;align-items:start}
#board{width:640px;height:640px;display:grid;grid-template-columns:repeat(10,1fr);grid-auto-rows:1fr;border:1px solid var(--cell-border);background:var(--card);box-shadow:0 6px 30px rgba(0,0,0,0.4);position:relative}
.cell{border:1px solid var(--cell-border);position:relative;overflow:visible;transition:background 200ms, box-shadow 200ms, transform 120ms}
.cell .num{position:absolute;top:6px;left:8px;font-size:12px;color:var(--muted);z-index:2}

/* clickable tile visuals — stronger backgrounds so colors are clearly visible */
.cell.clickable{cursor:pointer; transition:transform 100ms ease}
.cell.clickable:hover{transform:scale(1.02)}

/* **UNVISITED** dare tile: warm golden accent so skipped dares are clearly visible */
.cell.clickable.unvisited{
  background:linear-gradient(90deg, rgba(255,223,93,0.16), rgba(255,223,93,0.06));
  box-shadow:inset 0 0 0 2px rgba(255,200,60,0.06);
}

/* visited by player1 */
.cell.clickable.p1{background:linear-gradient(90deg, rgba(228,74,74,0.14), rgba(228,74,74,0.06)); box-shadow:inset 0 0 0 2px rgba(228,74,74,0.10)}
/* visited by player2 */
.cell.clickable.p2{background:linear-gradient(90deg, rgba(47,156,255,0.14), rgba(47,156,255,0.06)); box-shadow:inset 0 0 0 2px rgba(47,156,255,0.10)}
/* visited by both */
.cell.clickable.completed{background:linear-gradient(90deg, rgba(120,120,120,0.22), rgba(120,120,120,0.08)); box-shadow:inset 0 0 0 2px rgba(255,255,255,0.02)}

/* token */
.token{border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-weight:700;position:absolute;z-index:60;box-shadow:0 18px 36px rgba(0,0,0,0.28);transition:left 360ms, top 360ms; pointer-events:none}
.token.p1{background:var(--accent1)}.token.p2{background:var(--accent2)}
.token .initial{font-size:28px;line-height:1}

/* status UI */
#status{background:var(--panel);padding:18px;border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,0.35)}
#status h2{margin:0 0 12px 0;font-size:24px}
.table{width:100%;border-collapse:collapse}
.table th{background:#1e4a86;color:white;padding:10px;text-align:left;border-radius:6px}
.table td{padding:10px;border-bottom:1px solid rgba(255,255,255,0.03);color:var(--text)}
.dot{width:18px;height:18px;border-radius:50%;display:inline-block;margin-right:10px;vertical-align:middle;box-shadow:0 4px 10px rgba(0,0,0,0.2)}
.p1dot{background:var(--accent1)}.p2dot{background:var(--accent2)}
.controls{margin-top:10px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.controls input[type=number]{width:96px;padding:8px 10px;border-radius:6px;border:1px solid rgba(255,255,255,0.08);background:transparent;color:var(--text)}
#themeToggle{width:8px;height:8px;font-size:8px;padding:0;border-radius:4px;border:1px solid rgba(255,255,255,0.06);background:transparent;color:var(--muted);cursor:pointer;display:inline-flex;align-items:center;justify-content:center;line-height:1}

/* action buttons */
.actionBtn{padding:8px 12px;border-radius:8px;border:1px solid rgba(255,255,255,0.06);background:transparent;color:var(--text);cursor:pointer}
.actionBtn.start{ background:var(--start-bg); color:white; border:none; }
.actionBtn.start:active{ background:var(--start-bg-dark) }
.actionBtn.reset{ background:var(--reset-bg); color:white; border:none; opacity:0.95; }

/* roll */
.rollWrap{display:flex;justify-content:center;margin-top:18px}
.bigRoll{padding:14px 42px;font-size:18px;font-weight:800;border-radius:999px;border:none;background:linear-gradient(90deg,var(--accent2),var(--accent2-dark));color:white;cursor:pointer;width:240px;box-shadow:0 10px 30px rgba(47,156,255,0.12)}
.bigRoll.p1{background:linear-gradient(90deg,var(--accent1),var(--accent1-dark));box-shadow:0 10px 30px rgba(228,74,74,0.12)}
.bigRoll:active{transform:translateY(2px)}
.bigRoll[disabled]{opacity:0.5;cursor:not-allowed}

/* done */
#donePanel{background:var(--panel);padding:18px;border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,0.35);min-height:420px;max-height:740px;overflow:auto}
.doneTitle{font-size:18px;margin:0 0 10px 0}
.doneItem{padding:10px;border-radius:8px;margin-bottom:8px;background:rgba(255,255,255,0.02);display:flex;align-items:center;transition:background 180ms}
.doneItem.p1{background:linear-gradient(90deg, rgba(228,74,74,0.12), rgba(228,74,74,0.04))}
.doneItem.p2{background:linear-gradient(90deg, rgba(47,156,255,0.12), rgba(47,156,255,0.04))}
.doneItem.completed{background:rgba(60,60,60,0.6);box-shadow:inset 0 0 0 2px rgba(255,255,255,0.02)}
.doneItem .text{flex:1; font-weight:600}
.doneItem .badge { margin-left:8px; font-size:12px; padding:4px 8px; border-radius:999px; color:var(--text); opacity:0.95; background:rgba(255,255,255,0.04) }

/* modal */
.modalOverlay{position:fixed;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,0.5);display:flex;align-items:center;justify-content:center;z-index:200}
.modalCard{background:var(--card);padding:18px;border-radius:12px;max-width:520px;box-shadow:0 20px 50px rgba(0,0,0,0.6);text-align:center;color:var(--text);position:relative}
.modalHeaderBar{padding:10px;border-radius:8px;color:var(--text);font-weight:800;margin-bottom:12px}
.closeBtn{padding:8px 12px;border-radius:6px;border:none;cursor:pointer;background:var(--accent2);color:var(--text);margin-top:12px}

/* fireworks */
.fireworks{position:absolute;left:50%;transform:translateX(-50%);top:-80px;width:200px;height:90px;pointer-events:none}
.spark{position:absolute;width:8px;height:8px;border-radius:50%;opacity:0;transform:translateY(0);animation:burst 900ms ease-out forwards}
@keyframes burst{0%{opacity:1; transform:translateY(0) scale(1)}70%{opacity:1}100%{opacity:0; transform:translateY(-160px) scale(0.6)}}
@media(max-width:1200px){#layout{grid-template-columns:1fr} #board{width:520px;height:520px}}
</style>
</head>
<body class="">
<div id="layout">
  <div id="board"></div>

  <div id="status">
    <h2>Couple Game</h2>
    <table class="table">
      <thead><tr><th style="width:65%">Couple</th><th>Position</th></tr></thead>
      <tbody>
        <tr><td><span class="dot p1dot"></span><span id="name1">Rajat</span></td><td id="pos1">-</td></tr>
        <tr><td><span class="dot p2dot"></span><span id="name2">Shweta</span></td><td id="pos2">-</td></tr>
      </tbody>
    </table>

    <div class="controls">
      <label style="color:var(--muted)">Dice max</label>
      <input id="diceMax" type="number" min="1" value="6" />
      <button id="startBtn" class="actionBtn start">Start</button>
      <button id="resetBtn" class="actionBtn reset" disabled>Reset</button>
      <div id="themeToggle" title="Toggle theme" style="margin-left:auto;">☾</div>
    </div>

    <div class="rollWrap">
      <button id="bigRollBtn" class="bigRoll" disabled>ROLL</button>
    </div>
  </div>

  <div id="donePanel">
    <h3 class="doneTitle">Done Dares</h3>
    <div id="doneList"></div>
  </div>
</div>

<div id="modalRoot" style="display:none"></div>
<div class="toastContainer" id="toastContainer"></div>

<script>
const NO_DARE_MESSAGES = [
  "Better luck next time.",
  "Close one",
  "Oops — nothing here",
  "Missed it",
  "Not this time",
  "No dare here",
  "Nothing to do",
  "Empty tile",
  "Try again — fortune favors the bold.",
  "Clean square — next roll could be spicy.",
  "Bare tile — keep the energy up!",
  "Blank space — your moment is coming.",
  "No action — but great company.",
  "Neutral ground",
  "Pause here — destiny waits ahead.",
  "Dry patch — the next one might sizzle.",
  "Bland square — charm your partner anyway.",
  "Nothing found — cameo-free zone.",
  "Zilch — but the game’s still hot.",
  "Zero surprise",
  "Empty — collect vibes, not dares."
];

const BOARD_SIZE = 100;
const board = document.getElementById('board');
let cells = [];
for(let i=100;i>=1;i--){
  const c=document.createElement('div'); c.className='cell';
  const n=document.createElement('div'); n.className='num'; n.innerText=i; c.appendChild(n);
  board.appendChild(c); cells[i]=c;
}

// tokens
const p1token = document.createElement('div'); p1token.className='token p1'; p1token.style.pointerEvents='none'; document.body.appendChild(p1token);
const p2token = document.createElement('div'); p2token.className='token p2'; p2token.style.pointerEvents='none'; document.body.appendChild(p2token);

function setTokenInitialOnly(tokenEl, name){
  const initial = (name && name.length>0) ? name.trim()[0].toUpperCase() : '?';
  tokenEl.innerHTML = `<div class="initial">${initial}</div>`;
}
setTokenInitialOnly(p1token, document.getElementById('name1').innerText || 'P1');
setTokenInitialOnly(p2token, document.getElementById('name2').innerText || 'P2');

let gameId=null, state=null, lastMove=null;
let activeDiceMax = parseInt(document.getElementById('diceMax').value || '6');
let modalAutoCloseTimer = null;

document.getElementById('diceMax').addEventListener('input', (e)=>{
  const v = parseInt(e.target.value || '6');
  if(!isNaN(v) && v >= 1) activeDiceMax = v;
});

function updateTokenSizes(){
  const sample = cells[1];
  if(!sample) return;
  const rect = sample.getBoundingClientRect();
  const size = Math.round(Math.min(rect.width, rect.height));
  [p1token, p2token].forEach(t => {
    t.style.width = size + 'px';
    t.style.height = size + 'px';
    t.style.borderRadius = Math.round(size/2) + 'px';
    const initialDiv = t.querySelector('.initial');
    if(initialDiv){
      const fontSize = Math.max(10, Math.round(size * 0.42));
      initialDiv.style.fontSize = fontSize + 'px';
      initialDiv.style.lineHeight = '1';
    }
  });
  if(state) {
    placeToken(p1token, state.positions[0], 0, state.positions);
    placeToken(p2token, state.positions[1], 1, state.positions);
  } else {
    placeToken(p1token, 0, 0, [0,0]);
    placeToken(p2token, 0, 1, [0,0]);
  }
}
window.addEventListener('resize', ()=> setTimeout(updateTokenSizes, 80));
setTimeout(updateTokenSizes, 80);

function placeToken(tokenEl, pos, playerIndex, positions){
  const wrapperRect = document.getElementById('board').getBoundingClientRect();
  const tokenW = parseFloat(tokenEl.style.width) || 64;
  const tokenH = parseFloat(tokenEl.style.height) || 64;
  let leftPx, topPx;
  if(pos <= 0){
    const centerX = wrapperRect.left + (wrapperRect.width / 2);
    const spacing = Math.max(56, tokenW + 20);
    leftPx = centerX - (tokenW/2) + (playerIndex===0 ? -spacing : spacing);
    topPx = wrapperRect.top + wrapperRect.height + 28;
  } else {
    const cellRect = cells[pos].getBoundingClientRect();
    leftPx = cellRect.left + (cellRect.width/2) - (tokenW/2);
    topPx  = cellRect.top  + (cellRect.height/2) - (tokenH/2);
    if(positions && positions[0]===positions[1] && positions[0]===pos){
      leftPx += playerIndex===0 ? -Math.max(12, tokenW*0.28) : Math.max(12, tokenW*0.28);
    }
  }
  tokenEl.style.left = Math.round(leftPx) + 'px';
  tokenEl.style.top  = Math.round(topPx)  + 'px';
}

function clearClickableMarks(){
  for(let i=1;i<=BOARD_SIZE;i++){
    cells[i].classList.remove('clickable','p1','p2','completed','unvisited');
    cells[i].removeAttribute('data-pos');
  }
}

// clickable tiles: up to min(player positions). color by visited arrays.
function updateClickableTiles(s){
  clearClickableMarks();
  if(!s) return;
  const p1name = s.players[0];
  const p2name = s.players[1];
  const visited = s.visited_dares || {};
  const all = s.all_dares || {};
  const minPos = Math.min(s.positions[0] || 0, s.positions[1] || 0);
  for(let pos=1; pos<=minPos; pos++){
    if(all[pos]){
      const cell = cells[pos];
      cell.classList.add('clickable');
      cell.setAttribute('data-pos', String(pos));
      const visitors = visited[String(pos)] || [];
      if(Array.isArray(visitors) && visitors.length>0){
        if(visitors.length >= 2){
          cell.classList.add('completed');
        } else {
          if(visitors[0] === p1name) cell.classList.add('p1');
          else if(visitors[0] === p2name) cell.classList.add('p2');
          else cell.classList.add('unvisited');
        }
      } else {
        cell.classList.add('unvisited');
      }
    }
  }
}

// done list shows dares visited by at least one player; completed styling when both visited
function renderDoneList(all_dares, visited){
  const container = document.getElementById('doneList'); container.innerHTML = '';
  if(!visited || Object.keys(visited).length === 0){
    const note = document.createElement('div'); note.style.color='var(--muted)'; note.style.fontSize='13px'; note.innerText='(no done dares yet)';
    container.appendChild(note); return;
  }
  const entries = Object.entries(visited).filter(([k,v]) => Array.isArray(v) && v.length>0).sort((a,b)=>parseInt(a[0]) - parseInt(b[0]));
  if(entries.length===0){
    const note = document.createElement('div'); note.style.color='var(--muted)'; note.style.fontSize='13px'; note.innerText='(no done dares yet)';
    container.appendChild(note); return;
  }
  const p1name = document.getElementById('name1').innerText;
  const p2name = document.getElementById('name2').innerText;
  for(const [posStr, arr] of entries){
    const pos = parseInt(posStr);
    const text = (all_dares && all_dares[pos]) ? all_dares[pos] : '(dare text missing)';
    const item = document.createElement('div'); item.className='doneItem';
    if(arr.length >= 2){
      item.classList.add('completed');
      const t = document.createElement('div'); t.className='text'; t.innerText = text;
      const badge = document.createElement('div'); badge.className='badge'; badge.innerText = 'Both';
      item.appendChild(t); item.appendChild(badge);
    } else {
      if(arr[0] === p1name) item.classList.add('p1'); else if(arr[0] === p2name) item.classList.add('p2');
      const t = document.createElement('div'); t.className='text'; t.innerText = text;
      item.appendChild(t);
    }
    container.appendChild(item);
  }
}

// modal helpers (manual/auto)
function showDareModal(text, playerIndex, visitors=[]){
  if(modalAutoCloseTimer){ clearTimeout(modalAutoCloseTimer); modalAutoCloseTimer = null; }
  const root = document.getElementById('modalRoot'); root.innerHTML=''; root.style.display='block';
  const overlay = document.createElement('div'); overlay.className='modalOverlay';
  const card = document.createElement('div'); card.className='modalCard';
  const header = document.createElement('div'); header.className='modalHeaderBar';
  let headerText = 'Dare';
  if(visitors && visitors.length>0){
    headerText = visitors.join(' & ');
  }
  header.innerText = headerText;
  if(visitors && visitors.length>=2){
    header.style.background = 'linear-gradient(90deg, rgba(120,120,120,0.9), rgba(90,90,90,0.6))'; header.style.color='white';
  } else if(playerIndex === 0){
    header.style.background = 'linear-gradient(90deg,var(--accent1),var(--accent1-dark))'; header.style.color='white';
  } else {
    header.style.background = 'linear-gradient(90deg,var(--accent2),var(--accent2-dark))'; header.style.color='white';
  }
  const p = document.createElement('p'); p.innerText = text; p.style.marginTop = '6px'; p.style.fontWeight = '700';
  const close = document.createElement('button'); close.className='closeBtn'; close.innerText='Close';
  close.onclick = ()=>{ root.innerHTML=''; root.style.display='none'; };
  card.appendChild(header); card.appendChild(p); card.appendChild(close);
  overlay.appendChild(card); root.appendChild(overlay);
}

function showAutoNoDareModal(text, playerIndex, duration=3000){
  if(modalAutoCloseTimer){ clearTimeout(modalAutoCloseTimer); modalAutoCloseTimer = null; }
  const root = document.getElementById('modalRoot'); root.innerHTML=''; root.style.display='block';
  const overlay = document.createElement('div'); overlay.className='modalOverlay';
  const card = document.createElement('div'); card.className='modalCard';
  const header = document.createElement('div'); header.className='modalHeaderBar';
  header.innerText = (playerIndex===0?document.getElementById('name1').innerText:document.getElementById('name2').innerText);
  if(playerIndex===0){ header.style.background = 'linear-gradient(90deg,var(--accent1),var(--accent1-dark))'; header.style.color='white'; }
  else { header.style.background = 'linear-gradient(90deg,var(--accent2),var(--accent2-dark))'; header.style.color='white'; }
  const p = document.createElement('p'); p.innerText = text; p.style.marginTop = '8px'; p.style.fontWeight = '700';
  card.appendChild(header); card.appendChild(p);
  overlay.appendChild(card); root.appendChild(overlay);
  modalAutoCloseTimer = setTimeout(()=>{ root.innerHTML=''; root.style.display='none'; modalAutoCloseTimer = null; }, duration);
}

function showGlowModal(title, text, playerIndex){
  if(modalAutoCloseTimer){ clearTimeout(modalAutoCloseTimer); modalAutoCloseTimer = null; }
  const root = document.getElementById('modalRoot'); root.innerHTML=''; root.style.display='block';
  const overlay = document.createElement('div'); overlay.className='modalOverlay';
  const card = document.createElement('div'); card.className='modalCard';
  if(playerIndex === 0){
    card.style.boxShadow = '0 20px 50px rgba(0,0,0,0.6), 0 0 18px 3px rgba(228,74,74,0.18)';
  } else {
    card.style.boxShadow = '0 20px 50px rgba(0,0,0,0.6), 0 0 18px 3px rgba(47,156,255,0.18)';
  }
  const h = document.createElement('h2'); h.className='modalHeader'; h.innerText = title;
  const p = document.createElement('p'); p.innerText = text; p.style.marginTop='12px'; p.style.fontWeight='700';
  const close = document.createElement('button'); close.className='closeBtn'; close.innerText='Close';
  close.onclick = ()=>{ root.innerHTML=''; root.style.display='none'; };
  card.appendChild(h); card.appendChild(p); card.appendChild(close);
  overlay.appendChild(card); root.appendChild(overlay);
}

const themeToggle = document.getElementById('themeToggle');
let dark = true;
function applyTheme(){ if(dark) document.body.classList.remove('light'); else document.body.classList.add('light'); }
themeToggle.onclick = ()=>{ dark = !dark; applyTheme(); };
applyTheme();

function validateDiceBeforeStart(val){
  if(isNaN(val) || val < 2 || val > 6) return false;
  return true;
}

document.getElementById('startBtn').addEventListener('click', async ()=>{
  const p1 = document.getElementById('name1').innerText||'P1';
  const p2 = document.getElementById('name2').innerText||'P2';
  const diceInputVal = parseInt(document.getElementById('diceMax').value||'6');
  if(!validateDiceBeforeStart(diceInputVal)){
    alert('Please choose a Dice max between 2 and 6 (inclusive).');
    return;
  }
  activeDiceMax = diceInputVal;
  setTokenInitialOnly(p1token, p1);
  setTokenInitialOnly(p2token, p2);
  const res = await fetch('/api/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({player1:p1,player2:p2,dice_max:activeDiceMax})});
  const j = await res.json(); if(j.error){ alert(JSON.stringify(j)); return; }
  gameId = j.game_id; state = j.state; lastMove=null;
  document.getElementById('bigRollBtn').disabled = false;
  document.getElementById('resetBtn').disabled = false;
  document.getElementById('diceMax').disabled=true;
  document.getElementById('startBtn').classList.add('start');
  document.getElementById('resetBtn').classList.add('reset');
  updateAllFromState(state);
});

const shown80 = [false, false];

document.getElementById('bigRollBtn').addEventListener('click', async ()=>{
  if(!gameId) return alert('Start a game first');
  const res = await fetch('/api/roll',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({game_id:gameId})});
  const j = await res.json(); if(j.error){ alert(JSON.stringify(j)); return; }
  lastMove = j.move; state = j.state;
  document.getElementById('pos1').innerText = state.positions[0] === 0 ? '-' : state.positions[0];
  document.getElementById('pos2').innerText = state.positions[1] === 0 ? '-' : state.positions[1];

  if(lastMove.dare){
    const visitors = (state.visited_dares && state.visited_dares[String(lastMove.position)]) ? state.visited_dares[String(lastMove.position)] : [];
    showDareModal(lastMove.dare, lastMove.player_index, visitors);
  } else {
    const msg = NO_DARE_MESSAGES[Math.floor(Math.random()*NO_DARE_MESSAGES.length)];
    showAutoNoDareModal(msg, lastMove.player_index, 3000);
  }

  if(lastMove.reached80_first_time){
    if(!shown80[lastMove.player_index]){
      shown80[lastMove.player_index] = true;
      const playerName = lastMove.player || (lastMove.player_index===0?document.getElementById('name1').innerText:document.getElementById('name2').innerText);
      showGlowModal(
        playerName + ' reached 80!',
        playerName + ' if your Partner still wears any cloth then Remove it',
        lastMove.player_index
      );
    }
  }

  if(lastMove.winner){
    const winner = lastMove.winner;
    const loser = lastMove.loser;
    showGlowModal(
      winner + ' Won',
      'You Earn A sex with ' + loser,
      lastMove.player_index
    );
    document.getElementById('bigRollBtn').disabled = true;
  }

  setTokenInitialOnly(p1token, document.getElementById('name1').innerText);
  setTokenInitialOnly(p2token, document.getElementById('name2').innerText);
  updateAllFromState(state);
});

document.getElementById('resetBtn').addEventListener('click', async ()=>{
  if(!gameId) return alert('No active game');
  const res = await fetch('/api/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({game_id:gameId})});
  const j = await res.json(); if(j.error){ alert(JSON.stringify(j)); }
  gameId = null; state = null; lastMove = null;
  document.getElementById('pos1').innerText='-'; document.getElementById('pos2').innerText='-';
  document.getElementById('diceMax').disabled=false;
  document.getElementById('bigRollBtn').disabled = true;
  document.getElementById('resetBtn').disabled = true;
  shown80[0] = false; shown80[1] = false;
  document.getElementById('startBtn').classList.remove('start');
  document.getElementById('resetBtn').classList.remove('reset');
  const diceInputVal = parseInt(document.getElementById('diceMax').value||'6');
  activeDiceMax = (!isNaN(diceInputVal) && diceInputVal >= 1) ? diceInputVal : 6;
  clearClickableMarks();
  renderDoneList({}, {});
});

function updateAllFromState(s){
  if(!s) return;
  setTokenInitialOnly(p1token, document.getElementById('name1').innerText);
  setTokenInitialOnly(p2token, document.getElementById('name2').innerText);
  placeToken(p1token, s.positions[0], 0, s.positions);
  placeToken(p2token, s.positions[1], 1, s.positions);
  renderDoneList(s.all_dares || {}, s.visited_dares || {});
  updateClickableTiles(s);
  const currentIdx = (s && s.current_player) ? (s.players.indexOf(s.current_player) >=0 ? s.players.indexOf(s.current_player) : 0) : 0;
  const rollBtn = document.getElementById('bigRollBtn');
  rollBtn.classList.remove('p1','p2');
  rollBtn.classList.add(currentIdx===0 ? 'p1' : 'p2');
  updateTokenSizes();
}

// initial placement
setTimeout(()=>{ updateTokenSizes(); placeToken(p1token, 0, 0, [0,0]); placeToken(p2token, 0, 1, [0,0]); }, 120);

// board click handler
board.addEventListener('click', async (e)=>{
  const cell = e.target.closest('.cell'); if(!cell) return;
  const posStr = cell.getAttribute('data-pos');
  const n = parseInt(cell.querySelector('.num').innerText);
  if(posStr){
    const pos = parseInt(posStr);
    if(!gameId){ alert('Start a game first to preview dares'); return; }
    const res = await fetch(`/api/state/${gameId}`); const j = await res.json();
    if(j.error){ alert(JSON.stringify(j)); return; }
    const all = j.state.all_dares || {};
    const visitors = (j.state.visited_dares && j.state.visited_dares[String(pos)]) ? j.state.visited_dares[String(pos)] : [];
    if(all[pos]){
      showDareModal(all[pos], visitors && visitors[0] === j.state.players[0] ? 0 : 1, visitors);
    } else {
      alert('No dare at this cell.');
    }
    return;
  } else {
    if(!gameId){ return; }
    const res = await fetch(`/api/state/${gameId}`); const j = await res.json();
    if(j.error){ return; }
    const all = j.state.all_dares || {};
    if(all[n]){
      const root = document.getElementById('modalRoot'); root.innerHTML=''; root.style.display='block';
      const overlay = document.createElement('div'); overlay.className='modalOverlay';
      const card = document.createElement('div'); card.className='modalCard';
      const h = document.createElement('h3'); h.innerText = 'Preview';
      const p = document.createElement('p'); p.innerText = all[n]; p.style.color = 'var(--text)';
      const close = document.createElement('button'); close.className='closeBtn'; close.innerText='Close';
      close.onclick = ()=>{ root.innerHTML=''; root.style.display='none'; };
      card.appendChild(h); card.appendChild(p); card.appendChild(close); overlay.appendChild(card); root.appendChild(overlay);
    }
  }
});
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return Response(INDEX_HTML, mimetype='text/html')

def _open_browser_later(url, delay=0.6):
    def _open():
        time.sleep(delay)
        try: webbrowser.open_new_tab(url)
        except Exception: pass
    thr = threading.Thread(target=_open, daemon=True); thr.start()

if __name__ == '__main__':
    url = f'http://{HOST}:{PORT}/'
    logger.info("Starting Snake & Dare API on %s", url)
    if AUTO_OPEN_BROWSER: _open_browser_later(url)
    try:
        app.run(host=HOST, port=PORT, debug=False, use_reloader=False, threaded=False)
    except Exception as exc:
        logger.exception("Failed to start server: %s", exc)
        sys.exit(1)
