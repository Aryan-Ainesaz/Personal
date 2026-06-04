from flask import Flask, send_from_directory, request
from flask_socketio import SocketIO, emit, join_room
import random
import string
import time

app = Flask(__name__, static_folder='../static')
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='eventlet')


CASES = {
    'profitability': [
        {
            'title': 'RetailCo profit decline',
            'type': 'Profitability',
            'context': 'RetailCo, a mid-size UK fashion retailer, has seen profits drop 30% over 18 months despite stable revenues of £450M. The CEO has hired your team to identify the root cause and recommend a path to recovery.',
            'questions': [
                'What are the main branches of a profitability framework you would apply here? Walk through your structure.',
                'Revenue is stable but costs have risen significantly. Which cost categories would you investigate first and why?',
                'You discover logistics costs have risen 45% due to a new 3PL contract. What would you recommend to management?'
            ],
            'rubric': ['Framework structure', 'Hypothesis-driven thinking', 'Quantitative reasoning', 'Clear recommendation']
        },
        {
            'title': 'BrewCo margin squeeze',
            'type': 'Profitability',
            'context': 'BrewCo, a craft beer manufacturer with £120M revenue, has seen EBITDA margins fall from 18% to 9% in two years. Raw material costs are up, but so is competition.',
            'questions': [
                'How would you structure your initial analysis of BrewCo\'s margin issue?',
                'You find barley costs are up 60% globally. What levers does BrewCo have to protect margins?',
                'BrewCo\'s premium segment is growing but their standard range is loss-making. What would you advise?'
            ],
            'rubric': ['Cost vs revenue split', 'External vs internal factors', 'Portfolio strategy', 'Actionable recommendation']
        }
    ],
    'market-entry': [
        {
            'title': 'NeoBank EU expansion',
            'type': 'Market Entry',
            'context': 'A UK-based neobank with 3M customers is considering expanding into Germany, France, or Poland. They have £80M to deploy and want profitability in the new market within 3 years.',
            'questions': [
                'What framework would you use to evaluate which market to enter?',
                'Germany has strong incumbents. How would you assess the competitive landscape?',
                'Which market would you recommend and what would your go-to-market strategy be?'
            ],
            'rubric': ['Market sizing', 'Competitive analysis', 'Risk assessment', 'Market recommendation']
        },
        {
            'title': 'MedTech Asia entry',
            'type': 'Market Entry',
            'context': 'A European medical devices company (€600M revenue) wants to enter Asia. They are considering India, Japan, or Singapore as first entry point.',
            'questions': [
                'What are the key factors to assess when entering a regulated industry in a new geography?',
                'India is price-sensitive but large. Japan is premium but complex. How do you frame this trade-off?',
                'Recommend an entry strategy including market, mode of entry, and 3-year milestones.'
            ],
            'rubric': ['Regulatory awareness', 'Market sizing', 'Entry mode analysis', 'Milestone roadmap']
        }
    ],
    'ma': [
        {
            'title': 'TechCo SaaS acquisition',
            'type': 'M&A',
            'context': 'A FTSE 100 conglomerate is considering acquiring TechCo, a SaaS business with £40M ARR growing at 35% YoY. The asking price is £320M (8x ARR).',
            'questions': [
                'What are the key dimensions of a due diligence framework for a SaaS acquisition?',
                'The target has 120% net revenue retention but high SMB churn. How does this affect your valuation?',
                'At 8x ARR, is this fair? What synergies would justify the premium?'
            ],
            'rubric': ['DD framework', 'SaaS metrics', 'Valuation reasoning', 'Synergy analysis']
        },
        {
            'title': 'Consumer brand merger',
            'type': 'M&A',
            'context': 'Two mid-size consumer goods companies are considering a merger. Combined revenue would be £800M. Both operate in adjacent categories (beverages and snacks).',
            'questions': [
                'What strategic rationale would justify this merger?',
                'What are the biggest integration risks and how would you manage them?',
                'How would you structure the 100-day post-merger integration plan?'
            ],
            'rubric': ['Strategic logic', 'Risk identification', 'Integration planning', 'Value creation']
        }
    ],
    'growth': [
        {
            'title': 'FoodDelivery growth plateau',
            'type': 'Growth Strategy',
            'context': 'A food delivery platform has plateaued at £200M GMV after 4 years of rapid growth. Monthly active users have been flat for 6 months.',
            'questions': [
                'What are the potential root causes of the growth plateau?',
                'The platform has 85% market share in its home city. Where should it look for the next phase of growth?',
                'Design a growth strategy for the next 18 months with clear priorities and expected impact.'
            ],
            'rubric': ['Diagnosis quality', 'Growth vector identification', 'Prioritisation', '18-month roadmap']
        },
        {
            'title': 'EdTech global scale',
            'type': 'Growth Strategy',
            'context': 'An online learning platform with 500K paying subscribers in the UK wants to scale to 5M globally within 3 years. Current ARPU is £120/year.',
            'questions': [
                'What are the main growth levers available to the platform?',
                'They are considering US, India, and Southeast Asia as target markets. How would you prioritise?',
                'Build a high-level growth model — what assumptions drive reaching 5M subscribers?'
            ],
            'rubric': ['Growth levers', 'Market prioritisation', 'Revenue modelling', 'Realistic assumptions']
        }
    ]
}

ROOMS = {}
TIMER_TASKS = {}


def make_code(n=6):
    return ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(n))


def base_state(code, rounds, case_type, team_names):
    return {
        'code': code,
        'rounds': rounds,
        'caseType': case_type,
        'currentRound': 0,
        'status': 'lobby',
        'timeLeft': 900,
        'timerRunning': False,
        'teams': [{'name': name, 'members': [], 'score': 0, 'submitted': False} for name in team_names],
        'roundCases': [],
        'submissions': {}
    }


def choose_case(case_type):
    if case_type == 'random':
        pool = [case for cases in CASES.values() for case in cases]
    else:
        pool = CASES.get(case_type, [case for cases in CASES.values() for case in cases])
    return random.choice(pool)


def assign_cases(room):
    used = set()
    room['roundCases'] = []
    for _ in room['teams']:
        candidate = choose_case(room['caseType'])
        attempts = 0
        while candidate['title'] in used and attempts < 20:
            candidate = choose_case(room['caseType'])
            attempts += 1
        used.add(candidate['title'])
        room['roundCases'].append(candidate)


def room_snapshot(room):
    return {
        'code': room['code'],
        'rounds': room['rounds'],
        'caseType': room['caseType'],
        'currentRound': room['currentRound'],
        'status': room['status'],
        'timeLeft': room['timeLeft'],
        'timerRunning': room['timerRunning'],
        'teams': [
            {
                'name': team['name'],
                'members': list(team['members']),
                'score': team['score'],
                'submitted': team.get('submitted', False)
            }
            for team in room['teams']
        ],
        'roundCases': room['roundCases'],
        'submissions': room['submissions']
    }


def emit_state(code):
    room = ROOMS.get(code)
    if room:
        socketio.emit('room_state', room_snapshot(room), room=code)


def end_timer(code):
    room = ROOMS.get(code)
    if not room:
        return
    room['timerRunning'] = False
    TIMER_TASKS.pop(code, None)
    emit_state(code)
    socketio.emit('timer_end', {}, room=code)


def timer_task(code):
    while True:
        room = ROOMS.get(code)
        if not room or not room.get('timerRunning'):
            TIMER_TASKS.pop(code, None)
            return
        if room['timeLeft'] <= 0:
            end_timer(code)
            return
        time.sleep(1)
        room = ROOMS.get(code)
        if not room or not room.get('timerRunning'):
            TIMER_TASKS.pop(code, None)
            return
        room['timeLeft'] -= 1
        mins = room['timeLeft'] // 60
        secs = room['timeLeft'] % 60
        socketio.emit('timer', {'time': f'{mins:02d}:{secs:02d}', 'timeLeft': room['timeLeft']}, room=code)
        if room['timeLeft'] <= 0:
            end_timer(code)
            return


@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')


@socketio.on('connect')
def on_connect():
    emit('connected', {'msg': 'ok'})


@socketio.on('host_create')
def on_host_create(data):
    payload = data or {}
    code = (payload.get('code') or make_code(6)).upper()
    rounds = int(payload.get('rounds', 4) or 4)
    case_type = payload.get('caseType', 'random')
    team_names = payload.get('teamNames') or []
    team_count = int(payload.get('numTeams') or len(team_names) or 3)
    if not team_names:
        team_names = [f'Team {i+1}' for i in range(team_count)]
    room = base_state(code, rounds, case_type, team_names[:team_count])
    ROOMS[code] = room
    join_room(code)
    emit('host_created', {'code': code, 'room': room_snapshot(room)})
    emit_state(code)


@socketio.on('get_room')
def on_get_room(data):
    code = (data or {}).get('code', '').upper()
    room = ROOMS.get(code)
    if not room:
        emit('room_not_found', {'code': code})
        return
    emit('room_state', room_snapshot(room))


@socketio.on('player_join')
def on_player_join(data):
    payload = data or {}
    code = (payload.get('code') or '').upper()
    name = (payload.get('name') or 'Player').strip() or 'Player'
    team_idx = payload.get('teamIdx')
    if code not in ROOMS:
        emit('player_joined', {'success': False, 'error': 'Room not found'})
        return
    room = ROOMS[code]
    join_room(code)
    if team_idx is not None and 0 <= int(team_idx) < len(room['teams']):
        team = room['teams'][int(team_idx)]
        if name not in team['members']:
            team['members'].append(name)
        emit('player_joined', {'success': True, 'name': name, 'teamIdx': int(team_idx), 'room': room_snapshot(room)})
        emit_state(code)
    else:
        emit('team_options', {'teams': [team['name'] for team in room['teams']], 'room': room_snapshot(room)})


@socketio.on('start_round')
def on_start_round(data):
    code = (data or {}).get('code', '').upper()
    if code not in ROOMS:
        emit('error', {'error': 'Room not found'})
        return
    room = ROOMS[code]
    room['currentRound'] += 1
    room['status'] = 'round'
    room['timeLeft'] = int((data or {}).get('time', 900) or 900)
    room['timerRunning'] = True
    room['submissions'] = {}
    for team in room['teams']:
        team['submitted'] = False
    assign_cases(room)
    emit_state(code)
    socketio.emit('round_started', room_snapshot(room), room=code)
    if code not in TIMER_TASKS:
        TIMER_TASKS[code] = True
        socketio.start_background_task(timer_task, code)


@socketio.on('add_time')
def on_add_time(data):
    code = (data or {}).get('code', '').upper()
    seconds = int((data or {}).get('seconds', 0) or 0)
    room = ROOMS.get(code)
    if not room:
        emit('error', {'error': 'Room not found'})
        return
    room['timeLeft'] = max(0, room['timeLeft'] + seconds)
    emit_state(code)


@socketio.on('toggle_timer')
def on_toggle_timer(data):
    code = (data or {}).get('code', '').upper()
    room = ROOMS.get(code)
    if not room:
        emit('error', {'error': 'Room not found'})
        return
    room['timerRunning'] = not room['timerRunning']
    if room['timerRunning'] and code not in TIMER_TASKS:
        TIMER_TASKS[code] = True
        socketio.start_background_task(timer_task, code)
    emit_state(code)


@socketio.on('submit_answers')
def on_submit_answers(data):
    payload = data or {}
    code = (payload.get('code') or '').upper()
    team_idx = int(payload.get('teamIdx', -1))
    answers = payload.get('answers', {})
    room = ROOMS.get(code)
    if not room or team_idx < 0 or team_idx >= len(room['teams']):
        emit('error', {'error': 'Invalid submission'})
        return
    team = room['teams'][team_idx]
    team['submitted'] = True
    room['submissions'][str(team_idx)] = True
    score = 25 + sum(8 for answer in answers.values() if isinstance(answer, str) and len(answer.strip()) > 30)
    team['score'] += score
    emit_state(code)
    socketio.emit('submission_received', {'teamIdx': team_idx, 'score': team['score']}, room=code)


@socketio.on('next_round')
def on_next_round(data):
    code = (data or {}).get('code', '').upper()
    room = ROOMS.get(code)
    if not room:
        emit('error', {'error': 'Room not found'})
        return
    if room['currentRound'] >= room['rounds']:
        room['status'] = 'results'
        room['timerRunning'] = False
    else:
        room['status'] = 'lobby'
        room['timeLeft'] = 900
        room['timerRunning'] = False
    emit_state(code)


@socketio.on('end_game')
def on_end_game(data):
    code = (data or {}).get('code', '').upper()
    room = ROOMS.get(code)
    if not room:
        emit('error', {'error': 'Room not found'})
        return
    room['status'] = 'results'
    room['timerRunning'] = False
    emit_state(code)


if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000)
