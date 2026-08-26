# DETERMINISTIC REGIONAL ASSIGNMENT RULE SPECIFICATION
================================================================================
Setiap episenter atau koordinat deteksi dipetakan secara deterministik ke dalam tepat 1 dari 6 poligon GeoJSON resmi:
- Point-in-Polygon evaluation menggunakan Ray-Casting Algorithm.
- Boundary Events (< 0.05 deg dari perbatasan) ditetapkan ke region stasiun aktif terdekat (Nearest D_ACTIVE).
- Offshore Events di luar poligon kepulauan ditetapkan ke region busur tektonik terdekat.
