# Banca de jardín 3D (OBJ)

Banca de hierro fundido negro con listones de madera, modelada a partir de la foto de referencia.

| Archivo | Qué es |
|---|---|
| `banca_jardin.obj` | Malla (≈23 k vértices, 47 k triángulos, normales suaves y UV) |
| `banca_jardin.mtl` | Materiales `HierroNegro` y `Madera` |
| `madera.png` | Textura de veta de la madera |
| `generar_banca.py` | Script que regenera los tres archivos (`python3 generar_banca.py`) |

Unidades en centímetros (120 × 90 × 66 cm), eje Y hacia arriba, origen al centro del piso.

## Importar en After Effects (2024 o posterior)

1. Mantén los tres archivos (`.obj`, `.mtl`, `.png`) juntos en la misma carpeta.
2. `Archivo > Importar > Archivo…` y elige `banca_jardin.obj`.
3. Arrastra el modelo a una composición; en `Composición > Configuración > Renderizador 3D` usa **Advanced 3D**.
4. Agrega una cámara y una luz (o una luz de entorno) para verla bien. Si se ve pequeña o grande, ajusta la escala de la capa.
