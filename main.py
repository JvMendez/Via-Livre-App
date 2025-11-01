from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import os
import joblib
import networkx as nx
import pandas as pd
from io import BytesIO
import base64
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

app = Flask(__name__)
CORS(app)

MODEL_PATH = "rf_congestion_model.joblib"
ENCODERS_PATH = "encoders.joblib"

model = None
encoders = None
G = None

def init_app():
    global model, encoders, G
    
    if os.path.exists(MODEL_PATH):
        try:
            model = joblib.load(MODEL_PATH)
        except Exception as e:
            print(f"Erro ao carregar modelo: {e}")
            model = None
    
    if os.path.exists(ENCODERS_PATH):
        try:
            encoders = joblib.load(ENCODERS_PATH)
        except Exception as e:
            print(f"Erro ao carregar encoders: {e}")
            encoders = None
    
    G = nx.Graph()
    ruas = ['A', 'B', 'C', 'D', 'E', 'F']
    hospitais = ['H1', 'H2']
    
    for r in ruas + hospitais:
        G.add_node(r)
    
    G.add_edge('A', 'B', base_weight=1)
    G.add_edge('A', 'C', base_weight=2)
    G.add_edge('B', 'C', base_weight=1.5)
    G.add_edge('B', 'D', base_weight=2)
    G.add_edge('C', 'D', base_weight=1)
    G.add_edge('D', 'E', base_weight=2)
    G.add_edge('E', 'H1', base_weight=3)
    G.add_edge('D', 'H2', base_weight=2.5)
    G.add_edge('E', 'F', base_weight=1.5)
    G.add_edge('F', 'H2', base_weight=2)
    
    print("Aplicação inicializada!")

def encode_with_fallback(label_map, value):
    s = str(value)
    if s in label_map:
        return label_map[s]
    else:
        return len(label_map)

def peso_ajustado(origem, destino, base_dist, hora, dia, fluxo_est, clima, hospital_dest):
    global model, encoders
    
    if model is None or encoders is None:
        return base_dist
    
    try:
        map_o = encoders['map_rua_origem']
        map_d = encoders['map_rua_destino']
        map_h = encoders['map_hospital']
        
        o_enc = encode_with_fallback(map_o, origem)
        d_enc = encode_with_fallback(map_d, destino)
        h_enc = encode_with_fallback(map_h, hospital_dest)
        
        x = pd.DataFrame([[hora, dia, fluxo_est, clima, o_enc, d_enc, h_enc]],
                         columns=['hora', 'dia_semana', 'fluxo', 'clima', 'rua_origem_enc', 'rua_destino_enc', 'hospital_enc'])
        
        if hasattr(model, 'predict_proba'):
            prob = model.predict_proba(x)[0][1]
        else:
            prob = float(model.predict(x)[0])
        
        fator = 1.0 + 0.8 * prob
        return base_dist * fator
    except Exception as e:
        print(f"Erro ao calcular peso ajustado: {e}")
        return base_dist

def encontrar_rota(origem, hospital, hora, dia, fluxo_est, clima):
    global G, model
    
    if G is None:
        return None, float('inf'), None
    
    Gcopy = G.copy()
    
    for u, v, data in Gcopy.edges(data=True):
        base = data.get('base_weight', 1.0)
        adj = peso_ajustado(u, v, base, hora, dia, fluxo_est, clima, hospital)
        Gcopy[u][v]['weight'] = adj
        Gcopy[u][v]['adjusted_weight'] = adj
    
    try:
        caminho = nx.shortest_path(Gcopy, origem, hospital, weight='weight')
        peso_total = nx.shortest_path_length(Gcopy, origem, hospital, weight='weight')
        return caminho, peso_total, Gcopy
    except nx.NetworkXNoPath:
        return None, float('inf'), None
    except Exception as e:
        print(f"Erro ao encontrar rota: {e}")
        return None, float('inf'), None

def gerar_imagem_grafo(grafo, caminho):
    try:
        plt.clf()
        pos = nx.spring_layout(grafo, seed=42)
        
        fig, ax = plt.subplots(figsize=(10, 8))
        
        nx.draw_networkx_nodes(grafo, pos, node_size=800, node_color='lightblue', ax=ax)
        nx.draw_networkx_labels(grafo, pos, font_size=10, font_weight='bold', ax=ax)
        
        all_edges = list(grafo.edges())
        route_edges = [(caminho[i], caminho[i+1]) for i in range(len(caminho)-1)]
        non_route_edges = [e for e in all_edges if e not in route_edges and (e[1], e[0]) not in route_edges]
        
        nx.draw_networkx_edges(grafo, pos, edgelist=non_route_edges, 
                              edge_color='gray', alpha=0.5, width=1, ax=ax)
        
        nx.draw_networkx_edges(grafo, pos, edgelist=route_edges, 
                              edge_color='red', width=3, alpha=0.8, ax=ax)
        
        edge_labels = {(u, v): f"{d.get('adjusted_weight', d.get('weight', 0)):.2f}" 
                       for u, v, d in grafo.edges(data=True)}
        nx.draw_networkx_edge_labels(grafo, pos, edge_labels=edge_labels, 
                                    font_size=8, ax=ax)
        
        plt.title('Rota Livre - Melhor Caminho com Previsão de Congestionamento', 
                  fontsize=14, fontweight='bold')
        plt.axis('off')
        
        img_buffer = BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=100)
        img_buffer.seek(0)
        img_base64 = base64.b64encode(img_buffer.getvalue()).decode('utf-8')
        plt.close()
        
        return img_base64
    except Exception as e:
        print(f"Erro ao gerar imagem: {e}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/rotas', methods=['POST'])
def calcular_rota():
    try:
        data = request.json
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'Dados não fornecidos.'
            }), 400
        
        origem = data.get('origem')
        hospital = data.get('hospital')
        hora = int(data.get('hora', 8))
        dia = int(data.get('dia', 1))
        fluxo = int(data.get('fluxo', 100))
        clima = int(data.get('clima', 0))
        
        if not origem or not hospital:
            return jsonify({
                'success': False,
                'message': 'Origem e hospital são obrigatórios.'
            }), 400
        
        caminho, peso, grafo = encontrar_rota(origem, hospital, hora, dia, fluxo, clima)
        
        if caminho is None:
            return jsonify({
                'success': False,
                'message': 'Não foi possível encontrar uma rota.'
            }), 400
        
        if grafo is None:
            return jsonify({
                'success': False,
                'message': 'Erro ao processar grafo.'
            }), 500
        
        img_base64 = gerar_imagem_grafo(grafo, caminho)
        
        if img_base64 is None:
            return jsonify({
                'success': False,
                'message': 'Erro ao gerar imagem do grafo.'
            }), 500
        
        return jsonify({
            'success': True,
            'caminho': caminho,
            'peso': round(peso, 2),
            'imagem': img_base64
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro ao calcular rota: {str(e)}'
        }), 500

@app.route('/api/grafo/info', methods=['GET'])
def info_grafo():
    global G
    
    if G is None:
        return jsonify({'ruas': [], 'hospitais': []})
    
    ruas = ['A', 'B', 'C', 'D', 'E', 'F']
    hospitais = ['H1', 'H2']
    
    return jsonify({
        'ruas': ruas,
        'hospitais': hospitais
    })

if __name__ == '__main__':
    init_app()
    app.run(debug=True, port=5000)