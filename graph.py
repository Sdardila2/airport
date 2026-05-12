import pandas as pd
import numpy as np
from scipy.spatial import cKDTree
from haversine import haversine

class AirportGraph:
    def __init__(self):
        self.vertices = {}
        self.adjacency_list = {}
    
    def add_vertex(self, code, name, city, country, lat, lon):
        if code not in self.vertices:
            self.vertices[code] = {
                'name': name, 'city': city, 'country': country, 'lat': lat, 'lon': lon
            }
            self.adjacency_list[code] = {}
    
    def add_edge(self, code1, code2, distance):
        if code1 in self.adjacency_list and code2 in self.adjacency_list:
            self.adjacency_list[code1][code2] = distance
            self.adjacency_list[code2][code1] = distance
    
    def build_from_airports_csv(self, file_path, k_neighbors=3, max_distance_km=None):
        """
        Construye el grafo conectando cada aeropuerto con sus k vecinos más cercanos.
        - k_neighbors: número de conexiones por aeropuerto (se duplican aristas)
        - max_distance_km: si se especifica, ignora vecinos más lejanos que esto (opcional)
        """
        df = pd.read_csv(file_path)
        
        # Filtrar aeropuertos con código IATA válido (3 letras)
        valid_airports = []
        for _, row in df.iterrows():
            code = row.get('iata_code')
            if pd.isna(code) or not isinstance(code, str) or len(code) != 3:
                continue
            # Opcional: solo aeropuertos con servicio comercial (si la columna existe)
            # if row.get('scheduled_service') != 'yes': continue
            
            name = row['name']
            city = row.get('municipality', '') if pd.notna(row.get('municipality')) else ''
            country = row['iso_country']
            lat = row['latitude_deg']
            lon = row['longitude_deg']
            
            self.add_vertex(code, name, city, country, lat, lon)
            valid_airports.append((code, lat, lon))
        
        if not valid_airports:
            print("No se encontraron aeropuertos con IATA válido")
            return
        
        # Construir KDTree con coordenadas (lat, lon) en radianes o grados
        # Nota: el KDTree usa distancia euclidiana, que es aproximada en la esfera.
        # Para mejor exactitud, podríamos proyectar, pero para vecinos cercanos funciona bien.
        coords = np.array([[lat, lon] for _, lat, lon in valid_airports])
        tree = cKDTree(coords)
        
        codes = [code for code, _, _ in valid_airports]
        n = len(codes)
        
        # Para cada aeropuerto, buscar los k vecinos más cercanos
        # Consulta: k+1 porque el primero es sí mismo
        k_plus = k_neighbors + 1
        distances, indices = tree.query(coords, k=k_plus)
        
        # Añadir aristas
        for i, src_code in enumerate(codes):
            for j in range(1, k_plus):  # saltamos el índice 0 (él mismo)
                dist_km = distances[i][j]
                if max_distance_km and dist_km > max_distance_km:
                    continue
                dst_code = codes[indices[i][j]]
                # Calcular distancia real con haversine (más precisa)
                src_info = self.vertices[src_code]
                dst_info = self.vertices[dst_code]
                real_dist = haversine(src_info['lat'], src_info['lon'],
                                      dst_info['lat'], dst_info['lon'])
                self.add_edge(src_code, dst_code, real_dist)
        
        # Eliminar aristas duplicadas (el KDTree puede devolver simétricas, pero add_edge ya maneja)
        print(f"Grafo construido: {len(self.vertices)} aeropuertos, "
              f"{sum(len(v) for v in self.adjacency_list.values()) // 2} rutas")
    
    def get_vertex_info(self, code):
        return self.vertices.get(code)
    
    def get_all_vertices(self):
        return list(self.vertices.keys())