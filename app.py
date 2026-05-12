from flask import Flask, render_template, request, jsonify
import os
import re
from graph import AirportGraph
from algorithms import GraphAlgorithms
from visualization import MapVisualizer

app = Flask(__name__)

graph = AirportGraph()
algorithms = None
visualizer = None

def initialize_data():
    global algorithms, visualizer
    csv_file = "data/airports.csv"
    
    if not os.path.exists(csv_file):
        print(f"ERROR: No se encontró {csv_file}")
        return False
    
    try:
        print("Construyendo grafo desde aeropuertos (puede tomar unos segundos)...")
        graph.build_from_airports_csv(csv_file, k_neighbors=3)  # puedes cambiar k
        algorithms = GraphAlgorithms(graph)
        visualizer = MapVisualizer(graph)
        print("✅ Sistema listo")
        return True
    except Exception as e:
        print(f"Error inicializando: {e}")
        return False

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search')
def search():
    return render_template('search.html')

@app.route('/route')
def route():
    return render_template('route.html')

@app.route('/analysis')
def analysis():
    return render_template('analysis.html')

@app.route('/api/airport/<code>')
def get_airport(code):
    if not algorithms:
        return jsonify({'success': False, 'error': 'Sistema no inicializado'})
    
    info = graph.get_vertex_info(code.upper())
    return jsonify({'success': bool(info), 'data': info})

@app.route('/api/farthest/<code>')
def get_farthest_airports(code):
    if not algorithms:
        return jsonify([])
    
    farthest = algorithms.get_farthest_airports(code.upper(), 10)
    result = []
    for airport_code, distance in farthest:
        info = graph.get_vertex_info(airport_code)
        if info:
            result.append({
                'code': airport_code,
                'name': info['name'],
                'city': info['city'],
                'country': info['country'],
                'distance': round(distance, 2)
            })
    return jsonify(result)

@app.route('/api/shortest-path')
def get_shortest_path():
    if not algorithms:
        return jsonify({'success': False, 'error': 'Sistema no inicializado'})
    
    origin = request.args.get('origin', '').upper()
    destination = request.args.get('destination', '').upper()
    
    if not re.match(r'^[A-Z]{3}$', origin) or not re.match(r'^[A-Z]{3}$', destination):
        return jsonify({'success': False, 'error': 'Códigos inválidos (deben ser 3 letras)'})
    
    path, distance = algorithms.get_shortest_path(origin, destination)
    
    if path:
        route_details = []
        for code in path:
            info = graph.get_vertex_info(code)
            if info:
                route_details.append({
                    'code': code, 'name': info['name'], 'city': info['city'],
                    'country': info['country'], 'lat': info['lat'], 'lon': info['lon']
                })
        
        safe_origin = re.sub(r'\W+', '', origin)
        safe_dest = re.sub(r'\W+', '', destination)
        filename = f"static/ruta_{safe_origin}_{safe_dest}.html"
        visualizer.plot_shortest_path(path, filename)
        
        return jsonify({
            'success': True,
            'distance': round(distance, 2),
            'path': route_details,
            'map_url': f"/{filename}"
        })
    
    return jsonify({'success': False, 'error': 'No existe ruta entre esos aeropuertos'})

@app.route('/api/graph-analysis')
def get_graph_analysis():
    if not algorithms:
        return jsonify({'error': 'Sistema no inicializado'})
    
    is_connected, components = algorithms.is_connected()
    
    mst_results = []
    total_weight = 0
    for i, comp in enumerate(components, 1):
        weight, _ = algorithms.prim_mst(comp)
        total_weight += weight
        mst_results.append({'component': i, 'vertices': len(comp), 'weight': round(weight, 2)})
    
    num_routes = sum(len(neighbors) for neighbors in graph.adjacency_list.values()) // 2
    
    return jsonify({
        'is_connected': is_connected,
        'total_components': len(components),
        'total_airports': len(graph.vertices),
        'total_routes': num_routes,
        'mst': mst_results,
        'total_mst_weight': round(total_weight, 2)
    })

@app.route('/api/generate-map')
def generate_map():
    if not visualizer:
        return jsonify({'error': 'Sistema no inicializado'})
    
    filename = "static/airports_map.html"
    visualizer.plot_all_airports(filename)
    return jsonify({'map_url': f'/{filename}'})

@app.route('/test')
def test():
    return "Sistema inicializado"

if __name__ == '__main__':
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    if initialize_data():
        print("✅ Servidor corriendo en http://localhost:5001/")
    else:
        print("❌ Error: asegúrate de que existe data/airports.csv")
    
    app.run(debug=True, host='0.0.0.0', port=5001)