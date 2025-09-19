# 📋 Especificaciones del Sistema de Análisis de Vuelos de Drones Agrícolas

## 1. CONTEXTO DEL PROYECTO

### 1.1 Descripción General
Sistema modular en Python/PyQGIS para análisis integral de datos de vuelos de drones agrícolas de fumigación. El sistema procesa archivos GeoPackage con puntos GPS del vuelo y genera análisis espaciales, estadísticos y de calidad de aplicación de fitosanitarios.

### 1.2 Problema a Resolver
- Evaluar la calidad y uniformidad de aplicaciones de fitosanitarios
- Identificar zonas con problemas de aplicación
- Verificar cumplimiento de buenas prácticas agrícolas
- Optimizar futuras aplicaciones mediante análisis histórico
- Documentar trazabilidad para certificaciones

### 1.3 Usuarios Objetivo
- Operadores de drones agrícolas
- Ingenieros agrónomos
- Empresas de servicios de fumigación
- Productores agrícolas

## 2. DATOS DE ENTRADA

### 2.1 Formato
- **Tipo**: GeoPackage con geometría de puntos
- **Sistema de coordenadas**: Típicamente WGS84 o proyección local
- **Frecuencia de captura**: 1-5 Hz (1-5 puntos por segundo)

### 2.2 Campos Disponibles
| Campo | Tipo | Unidad | Descripción | Rango Típico |
|-------|------|--------|-------------|--------------|
| fid | Integer | - | Identificador único | - |
| DeltaT | Float | °C | Diferencial térmico | 2-10 |
| Hora | Time | HH:MM:SS | Hora del registro | - |
| Fecha | Date | YYYY/MM/DD | Fecha del vuelo | - |
| VientoDire | Integer | grados | Dirección del viento | 0-360 |
| Viento | Float | km/h | Velocidad del viento | 0-20 |
| Altura | Float | m | Altura de vuelo sobre terreno | 2-5 |
| ProductoHec | Float | L/ha | Tasa de aplicación | 0-30 |
| Velocidad | Float | km/h | Velocidad de vuelo | 0-35 |
| Temperatura | Float | °C | Temperatura ambiente | 10-40 |
| Ancho | Float | m | Ancho de aplicación | 5-15 |
| Humedad | Float | % | Humedad relativa | 20-90 |

### 2.3 Estados de Operación
- **Aplicación activa**: ProductoHec > 0.1 L/ha
- **Traslado/sin aplicación**: ProductoHec ≤ 0.1 L/ha
- **Giros en cabeceras**: Detectables por cambios de dirección

## 3. ARQUITECTURA DEL SISTEMA

### 3.1 Estructura Modular

```
drone_analysis_system/
│
├── drone_analysis_master.py    # Controlador principal
├── data_preparation.py          # Preparación y validación
├── statistical_analysis.py      # Análisis estadístico
├── polygon_generator.py          # Generación de polígonos
├── thematic_mapping.py          # Mapas temáticos
├── quality_control.py           # Control de calidad
├── report_generator.py          # Generación de reportes
│
├── config.py                    # Configuración global
└── utils.py                     # Funciones auxiliares
```

### 3.2 Flujo de Procesamiento

```
[GeoPackage Input] 
        ↓
[1. Data Preparation] → Validación, limpieza, cálculo de campos
        ↓
[2. Statistical Analysis] → Métricas globales y por zonas
        ↓
    ┌───┴───┐
    ↓       ↓
[3. Polygons] [4. Maps] → Grillas y mapas temáticos
    ↓       ↓
    └───┬───┘
        ↓
[5. Quality Control] → Evaluación integral
        ↓
[6. Report Generator] → Salidas finales
```

## 4. ESPECIFICACIONES DETALLADAS POR MÓDULO

### 4.1 DATA_PREPARATION.PY

#### Funciones Principales:
1. **validate_fields()**: Verificar existencia de campos requeridos
2. **clean_outliers()**: Detectar y manejar valores atípicos
3. **calculate_derived_fields()**: Agregar campos calculados
4. **separate_trajectories()**: Dividir aplicación vs traslado
5. **check_data_integrity()**: Verificar consistencia temporal/espacial

#### Campos Derivados a Calcular:
- **DeltaT_Real**: Si no existe, calcular desde Temperatura y punto de rocío
- **Tiempo_Aplicacion**: Duración en cada punto
- **Distancia_Punto**: Distancia al punto anterior
- **Cambio_Direccion**: Ángulo de giro
- **Estado_Operacion**: 'APLICANDO', 'TRASLADO', 'GIRO'

#### Validaciones:
- Velocidad: 0-40 km/h
- Altura: 0.5-10 m
- ProductoHec: 0-50 L/ha
- Temperatura: -10 a 50°C
- Humedad: 0-100%
- Viento: 0-30 km/h

### 4.2 STATISTICAL_ANALYSIS.PY

#### Análisis Globales:
```python
# Métricas a calcular:
- Total de puntos y tiempo de vuelo
- Área total cubierta (convex hull y buffer)
- Hectáreas efectivas aplicadas
- Producto total aplicado (litros)
- Velocidad promedio/mediana/CV%
- Altura promedio/mediana/CV%
- Condiciones meteorológicas promedio
```

#### Análisis Temporales:
- Evolución de parámetros por tiempo
- Identificación de tendencias
- Detección de cambios abruptos
- Períodos óptimos vs problemáticos

#### Indicadores Clave:
1. **IUA (Índice de Uniformidad de Aplicación)**
   ```
   IUA = 100 * (1 - CV_ProductoHec/100)
   Donde CV = (desviación_estándar/media) * 100
   ```

2. **ICO (Índice de Condiciones Óptimas)**
   ```
   ICO = (Puntos_Condiciones_Optimas / Total_Puntos) * 100
   
   Condiciones óptimas:
   - Delta T: 2-8°C
   - Viento: < 10 km/h
   - Temperatura: 10-30°C
   - Humedad: 40-80%
   ```

3. **IEO (Índice de Eficiencia Operacional)**
   ```
   IEO = (Tiempo_Aplicando / Tiempo_Total) * 100
   ```

### 4.3 POLYGON_GENERATOR.PY

#### Tipos de Grillas:
1. **Hexagonal** (recomendada): Mejor para análisis espacial
2. **Rectangular**: Más simple, alineada con el cultivo
3. **Adaptativa**: Basada en densidad de puntos

#### Tamaño de Celdas:
- Default: 25x25 metros (0.0625 ha)
- Configurable: 10-100 metros

#### Atributos por Polígono:
```python
polygon_attributes = {
    'id': 'Identificador único',
    'area_ha': 'Área en hectáreas',
    'puntos_n': 'Cantidad de puntos',
    'producto_mean': 'Promedio L/ha',
    'producto_std': 'Desviación estándar',
    'producto_cv': 'Coeficiente de variación %',
    'producto_min': 'Mínimo L/ha',
    'producto_max': 'Máximo L/ha',
    'producto_total': 'Total litros aplicados',
    'altura_mean': 'Altura promedio',
    'velocidad_mean': 'Velocidad promedio',
    'delta_t_mean': 'Delta T promedio',
    'viento_mean': 'Viento promedio',
    'tiempo_seg': 'Tiempo en segundos',
    'pasadas_n': 'Número de pasadas',
    'superposicion': 'Porcentaje de superposición',
    'calidad_score': 'Índice de calidad 0-100',
    'estado': 'OPTIMO/ACEPTABLE/REVISAR/SIN_APLICAR'
}
```

#### Cálculo de Calidad por Polígono:
```
calidad_score = promedio_ponderado(
    uniformidad: 40% (basado en CV),
    condiciones: 30% (Delta T, viento),
    cobertura: 20% (puntos por área),
    operacional: 10% (velocidad, altura)
)
```

### 4.4 THEMATIC_MAPPING.PY

#### Mapas a Generar:

1. **Mapa de Calor de Aplicación**
   - Kernel density con peso en ProductoHec
   - Radio: 15-20 metros
   - Resolución: 2 metros

2. **Mapa de Delta T**
   - Clasificación por rangos:
     * <2°C: Muy bajo (riesgo inversión)
     * 2-8°C: Óptimo
     * 8-10°C: Aceptable
     * >10°C: Alto (riesgo evaporación)

3. **Mapa de Altura de Vuelo**
   - Interpolación IDW
   - Identificar variaciones >0.5m

4. **Mapa de Velocidad de Viento**
   - Clasificación:
     * 0-3 km/h: Calma
     * 3-8 km/h: Ideal
     * 8-12 km/h: Precaución
     * >12 km/h: Riesgo alto

5. **Mapa de Eficiencia Operacional**
   - Combinación de velocidad y ProductoHec
   - Identificar zonas de baja eficiencia

6. **Mapa de Trayectorias**
   - Líneas de vuelo coloreadas por estado
   - Verde: Aplicando
   - Amarillo: Velocidad baja
   - Rojo: Sin aplicar/traslado

#### Estilos y Simbología:
```python
# Rampa de colores estándar para aplicación
color_ramp = {
    'sin_aplicar': QColor(255, 255, 255, 0),
    'muy_bajo': QColor(255, 0, 0),      # Rojo
    'bajo': QColor(255, 165, 0),        # Naranja
    'medio': QColor(255, 255, 0),       # Amarillo
    'optimo': QColor(0, 255, 0),        # Verde
    'alto': QColor(0, 0, 255)           # Azul
}
```

### 4.5 QUALITY_CONTROL.PY

#### Análisis Multi-paramétrico:

1. **Control de Aplicación**
   - Tasa objetivo vs real
   - Uniformidad (CV < 20% ideal)
   - Cobertura (sin gaps > 5m)

2. **Control Meteorológico**
   ```python
   parametros_optimos = {
       'delta_t': (2, 8),        # °C
       'viento': (3, 10),        # km/h
       'temperatura': (10, 30),  # °C
       'humedad': (40, 80)       # %
   }
   ```

3. **Control Operacional**
   - Velocidad: 15-25 km/h ideal
   - Altura: ±0.5m del objetivo
   - Ancho efectivo vs teórico

#### Detección de Problemas:
- **Deriva potencial**: Viento >10 km/h + dirección
- **Evaporación**: Delta T >10°C
- **Inversión térmica**: Delta T <2°C
- **Superposición excesiva**: >20% overlap
- **Gaps de aplicación**: >5 metros sin cobertura

#### Sistema de Alertas:
```python
alertas = {
    'CRITICO': 'Condiciones fuera de normativa',
    'ALTO': 'Riesgo de mala aplicación',
    'MEDIO': 'Revisar zonas específicas',
    'BAJO': 'Aplicación aceptable',
    'OK': 'Aplicación óptima'
}
```

### 4.6 REPORT_GENERATOR.PY

#### Contenido del Reporte:

1. **Resumen Ejecutivo**
   - Fecha, hora, operador
   - Hectáreas aplicadas
   - Producto total usado
   - Calificación general

2. **Estadísticas Detalladas**
   - Tabla de métricas
   - Gráficos temporales
   - Distribuciones

3. **Mapas**
   - Vista general
   - Mapas temáticos clave
   - Zonas problemáticas

4. **Recomendaciones**
   - Zonas a re-aplicar
   - Mejoras sugeridas
   - Próximos pasos

#### Formatos de Salida:
- PDF: Reporte completo
- HTML: Versión interactiva
- CSV: Datos tabulares
- XLSX: Excel con múltiples hojas

## 5. CONFIGURACIÓN GLOBAL (CONFIG.PY)

```python
# Umbrales de aplicación
UMBRAL_APLICACION_MIN = 0.1  # L/ha
TASA_OBJETIVO = 10.0          # L/ha

# Parámetros meteorológicos óptimos
DELTA_T_MIN = 2.0
DELTA_T_MAX = 8.0
VIENTO_MAX = 10.0
TEMP_MIN = 10.0
TEMP_MAX = 30.0
HUMEDAD_MIN = 40.0
HUMEDAD_MAX = 80.0

# Parámetros operacionales
VELOCIDAD_MIN = 15.0  # km/h
VELOCIDAD_MAX = 25.0  # km/h
ALTURA_OBJETIVO = 3.0  # metros
ALTURA_TOLERANCIA = 0.5  # metros
ANCHO_APLICACION = 9.3  # metros

# Grilla de análisis
GRID_SIZE = 25  # metros
GRID_TYPE = 'hexagonal'  # 'hexagonal' o 'rectangular'

# Mapas
HEATMAP_RADIUS = 15  # metros
RASTER_RESOLUTION = 2  # metros

# Calidad
CV_OBJETIVO = 15  # Coeficiente de variación objetivo %
SUPERPOSICION_MAX = 20  # % máximo aceptable
GAP_MAX = 5  # metros máximo sin cobertura
```

## 6. UTILIDADES COMUNES (UTILS.PY)

### Funciones Auxiliares:
```python
# Cálculos geométricos
- calculate_distance(point1, point2)
- calculate_bearing(point1, point2)
- create_buffer_union(points, width)

# Estadísticas
- calculate_cv(values)
- remove_outliers(values, method='IQR')
- weighted_average(values, weights)

# Conversiones
- ms_to_kmh(velocity)
- celsius_to_fahrenheit(temp)
- calculate_dew_point(temp, humidity)
- calculate_delta_t(temp, humidity)

# Visualización
- apply_graduated_style(layer, field, ranges, colors)
- create_color_ramp(min_val, max_val, colors)
- add_map_labels(layer, field)

# Validación
- validate_coordinate(lat, lon)
- check_temporal_consistency(timestamps)
- validate_ranges(value, min_val, max_val)

# Logging
- setup_logger(name, level)
- log_process_start(process_name)
- log_process_end(process_name, status)
```

## 7. CONSIDERACIONES TÉCNICAS

### 7.1 Rendimiento
- Usar spatial index para operaciones geométricas
- Procesar en chunks para archivos grandes (>100k puntos)
- Cachear cálculos costosos
- Considerar multiprocessing para grillas

### 7.2 Compatibilidad
- QGIS 3.16+ requerido
- Python 3.7+
- Librerías: numpy, pandas, matplotlib
- Processing framework de QGIS

### 7.3 Manejo de Errores
```python
# Estructura estándar de error handling
try:
    # operación
except SpecificError as e:
    log.error(f"Error específico: {e}")
    # acción correctiva
except Exception as e:
    log.critical(f"Error inesperado: {e}")
    # rollback si es necesario
finally:
    # limpieza
```

### 7.4 Testing
- Unit tests para cada función de utils
- Integration tests para flujo completo
- Validación con datasets de ejemplo
- Casos edge: archivos vacíos, un solo punto, etc.

## 8. PRIORIDADES DE IMPLEMENTACIÓN

### Fase 1 (MVP - Mínimo Producto Viable)
1. **data_preparation.py** - Crítico para todo lo demás
2. **polygon_generator.py** - Core del análisis espacial
3. **thematic_mapping.py** - Visualización básica

### Fase 2 (Mejoras)
4. **quality_control.py** - Valor agregado
5. **statistical_analysis.py** - Métricas avanzadas

### Fase 3 (Completo)
6. **report_generator.py** - Documentación
7. **drone_analysis_master.py** - Integración total

## 9. EJEMPLO DE USO ESPERADO

```python
# Uso desde QGIS Python Console
from drone_analysis_master import DroneAnalysisMaster

# Configurar análisis
analyzer = DroneAnalysisMaster()
analyzer.set_input_layer('vuelo_20250917.gpkg')
analyzer.configure(
    grid_size=25,
    grid_type='hexagonal',
    filter_zeros=True,
    threshold=0.1
)

# Ejecutar análisis completo
results = analyzer.run_full_analysis(
    prepare_data=True,
    generate_polygons=True,
    create_maps=['heatmap', 'delta_t', 'height'],
    quality_control=True,
    generate_report=True
)

# Resultados disponibles como diccionario
print(f"Área aplicada: {results['area_ha']} ha")
print(f"Uniformidad: {results['iua']}%")
print(f"Condiciones óptimas: {results['ico']}%")
```

## 10. CRITERIOS DE ÉXITO

### Funcionales
✅ Procesar archivos de 10k-500k puntos
✅ Generar todos los mapas en <2 minutos
✅ Detectar >95% de problemas de aplicación
✅ Reportes automáticos completos

### Calidad
✅ Código modular y mantenible
✅ Documentación completa
✅ Error handling robusto
✅ UI intuitiva

### Valor Agregado
✅ Reducir tiempo de análisis de horas a minutos
✅ Identificar oportunidades de mejora
✅ Documentar trazabilidad
✅ Optimizar futuras aplicaciones

---

## NOTAS ADICIONALES

- Los valores de ProductoHec = 0 generalmente indican traslado o giro
- El Delta T es crítico para aplicaciones de herbicidas
- La superposición >20% puede causar fitotoxicidad
- Guardar siempre los datos originales sin modificar
- Considerar zonas buffer en bordes del lote

## CONTACTO Y REFERENCIAS

- Normativas locales de aplicación aérea
- Manual del fabricante del drone
- Guías de buenas prácticas agrícolas
- Especificaciones de productos fitosanitarios

---

*Documento de especificaciones v1.0 - Sistema de Análisis de Vuelos de Drones Agrícolas*
