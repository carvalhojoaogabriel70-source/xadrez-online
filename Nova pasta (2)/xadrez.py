import os
from flask import Flask, render_template_string
from flask_socketio import SocketIO, emit, join_room
from flask_cors import CORS

app = Flask(__name__)
CORS(app)
# Configurado para funcionar online com alto desempenho
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ChessLab Elite</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://unpkg.com/@chrisoakman/chessboardjs@1.0.0/dist/chessboard-1.0.0.min.css">
    <script src="https://code.jquery.com/jquery-3.5.1.min.js"></script>
    <script src="https://unpkg.com/@chrisoakman/chessboardjs@1.0.0/dist/chessboard-1.0.0.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/chess.js/0.10.3/chess.min.js"></script>
    <script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
    <style>
        .chessboard-63f30 { border: none !important; border-radius: 4px; }
        .white-1e1d7 { background-color: #ebecd0 !important; }
        .black-3c85d { background-color: #779556 !important; }
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-thumb { background: #3f3f46; border-radius: 10px; }
    </style>
</head>
<body class="bg-[#161512] text-zinc-200 min-h-screen flex items-center justify-center p-4 font-sans">

    <div class="max-w-6xl w-full grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        <div class="lg:col-span-2 space-y-4">
            <div class="flex justify-between items-center bg-[#262421] p-4 rounded shadow-lg">
                <div class="flex items-center gap-3">
                    <div class="w-10 h-10 bg-indigo-600 rounded flex items-center justify-center font-bold">VS</div>
                    <div>
                        <h2 class="font-bold text-white">Partida Online</h2>
                        <p id="status" class="text-xs text-zinc-400 text-indigo-400">Conectando ao servidor...</p>
                    </div>
                </div>
                <button onclick="resetGame()" class="text-xs bg-zinc-700 hover:bg-zinc-600 px-4 py-2 rounded transition font-bold uppercase tracking-wider">Reiniciar</button>
            </div>
            
            <div id="board" class="w-full shadow-2xl shadow-black/50"></div>
        </div>

        <div class="flex flex-col h-full space-y-4">
            <div class="bg-[#262421] flex-1 rounded shadow-lg flex flex-col overflow-hidden border border-zinc-800">
                <div class="p-4 border-b border-zinc-800 bg-[#21201d]">
                    <h3 class="font-bold flex items-center gap-2">
                        <span class="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                        Chat da Partida
                    </h3>
                </div>
                
                <div id="chat-box" class="flex-1 p-4 overflow-y-auto space-y-3 text-sm min-h-[300px]">
                    <div class="text-zinc-500 italic text-center">Início da conversa</div>
                </div>

                <form id="chat-form" class="p-3 bg-[#21201d] flex gap-2">
                    <input id="chat-input" type="text" placeholder="Escreva uma mensagem..." autocomplete="off"
                        class="flex-1 bg-zinc-800 border-none rounded px-3 py-2 text-sm focus:ring-2 focus:ring-indigo-500 outline-none">
                    <button class="bg-indigo-600 px-4 py-2 rounded hover:bg-indigo-500 transition">
                        <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20"><path d="M10.894 2.553a1 1 0 00-1.788 0l-7 14a1 1 0 001.169 1.409l5-1.429A1 1 0 009 15.571V11a1 1 0 112 0v4.571a1 1 0 00.725.962l5 1.428a1 1 0 001.17-1.408l-7-14z"></path></svg>
                    </button>
                </form>
            </div>
        </div>
    </div>

    <script>
        const socket = io();
        const game = new Chess();
        const room = '999'; 
        let board = null;

        // --- LÓGICA DO CHAT ---
        const chatForm = document.getElementById('chat-form');
        const chatInput = document.getElementById('chat-input');
        const chatBox = document.getElementById('chat-box');

        chatForm.onsubmit = (e) => {
            e.preventDefault();
            if (chatInput.value.trim()) {
                const msg = chatInput.value;
                socket.emit('chat', { room, msg });
                appendMsg('Você', msg, 'text-indigo-400');
                chatInput.value = '';
            }
        };

        function appendMsg(user, msg, colorClass) {
            const div = document.createElement('div');
            div.innerHTML = `<span class="${colorClass} font-bold">${user}:</span> <span class="text-zinc-300">${msg}</span>`;
            chatBox.appendChild(div);
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        socket.on('chat', (data) => {
            appendMsg('Amigo', data.msg, 'text-zinc-400');
        });

        // --- LÓGICA DO XADREZ ---
        function onDragStart(source, piece) {
            if (game.game_over()) return false;
            if ((game.turn() === 'w' && piece.search(/^b/) !== -1) ||
                (game.turn() === 'b' && piece.search(/^w/) !== -1)) return false;
        }

        function onDrop(source, target) {
            let move = game.move({ from: source, to: target, promotion: 'q' });
            if (move === null) return 'snapback';
            socket.emit('move', { room: room, move: move.san });
            updateStatus();
        }

        function onSnapEnd() { board.position(game.fen()); }

        function updateStatus() {
            let status = game.in_checkmate() ? 'FIM: Xeque-mate!' : 
                         game.in_draw() ? 'Empate!' : 
                         'Vez das ' + (game.turn() === 'w' ? 'Brancas' : 'Pretas');
            document.getElementById('status').innerText = status;
        }

        socket.on('connect', () => {
            socket.emit('join', { room: room });
            document.getElementById('status').innerText = "Conectado. Boa sorte!";
        });

        socket.on('move', (move) => {
            game.move(move);
            board.position(game.fen());
            updateStatus();
        });

        board = Chessboard('board', {
            draggable: true,
            position: 'start',
            onDragStart,
            onDrop,
            onSnapEnd,
            pieceTheme: 'https://chessboardjs.com/img/chesspieces/wikipedia/{piece}.png'
        });

        function resetGame() {
            game.reset();
            board.start();
            updateStatus();
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@socketio.on('join')
def handle_join(data):
    join_room(data['room'])

@socketio.on('move')
def handle_move(data):
    emit('move', data['move'], to=data['room'], include_self=False)

@socketio.on('chat')
def handle_chat(data):
    emit('chat', data, to=data['room'], include_self=False)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    socketio.run(app, host='0.0.0.0', port=port)