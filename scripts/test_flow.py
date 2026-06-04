import socketio
import time

SERVER = 'http://localhost:5000'

def run():
    host = socketio.Client()
    player = socketio.Client()
    room_code = {'value': None}

    @host.event
    def connect():
        print('host connected')

    @player.event
    def connect():
        print('player connected')

    @host.on('host_created')
    def on_host_created(data):
        print('host_created', data)
        room_code['value'] = data.get('code')

    @host.on('room_state')
    def on_room_state(data):
        print('host room_state', data['status'], data['code'])

    @player.on('room_state')
    def on_player_room_state(data):
        print('player room_state', data['status'], data['code'])

    @player.on('player_joined')
    def on_player_joined(d):
        print('player_joined', d)

    @player.on('submission_received')
    def on_submission_received(d):
        print('submission_received', d)

    host.connect(SERVER)
    host.emit('host_create', {'code': 'ROOM1', 'numTeams': 3, 'teamNames': ['Alpha', 'Bravo', 'Charlie'], 'caseType': 'random', 'rounds': 4})
    time.sleep(1)

    player.connect(SERVER)
    player.emit('player_join', {'code': 'ROOM1', 'name': 'Tester', 'teamIdx': 0})
    time.sleep(1)

    host.emit('start_round', {'code': 'ROOM1', 'time': 60})
    time.sleep(1)
    player.emit('submit_answers', {'code': 'ROOM1', 'teamIdx': 0, 'answers': {'0': 'This is a long enough answer to score points.'}})
    time.sleep(1)

    host.disconnect()
    player.disconnect()

if __name__ == '__main__':
    run()
