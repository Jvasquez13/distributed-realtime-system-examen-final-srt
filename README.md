# Sistema Distribuido de Monitoreo de Humedad de la Tierra en Tiempo Real

Proyecto final orientado a demostrar estructuras de datos, algoritmos, programación concurrente, manejo de eventos y persistencia transaccional.

## Características principales
- Registro de sensores y zonas de cultivo.
- Procesamiento concurrente de lecturas mediante `asyncio.Queue`.
- Persistencia transaccional en SQLite con modo WAL.
- Generación automática de alertas por umbrales, batería baja y tendencia descendente.
- Arquitectura modular y pruebas automatizadas.
- Simulación multi-sensor para reproducir escenarios de tiempo real.

## Estructura del proyecto
```text
final_project_humedad/
├── data/
├── docs/
├── src/realtime_moisture/
├── tests/
├── README.md
├── requirements.txt
└── run_demo.py
```

## Requisitos
- Python 3.11 o superior.

## Instalación
```bash
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecución de la demo
```bash
PYTHONPATH=src python run_demo.py
```

## Ejecución de pruebas
```bash
PYTHONPATH=src pytest -q
```

## Flujo de funcionamiento
1. Los sensores (reales o simulados) publican eventos de humedad.
2. El bus de eventos desacopla productores y consumidor.
3. El servicio central valida cada lectura y actualiza analítica de ventana deslizante.
4. El motor de alertas aplica reglas de negocio.
5. Lectura y alertas se almacenan dentro de una misma transacción.
6. El sistema expone consultas de resumen, lecturas recientes y alertas recientes.

## Casos límite manejados
- Lecturas fuera de rango.
- Sensores no registrados.
- Batería críticamente baja.
- Tendencias persistentes de sequedad.
- Escrituras concurrentes serializadas para mantener consistencia.

## Posibles mejoras futuras
- Sincronización real entre nodos mediante broker de mensajería.
- API REST para visualización en dashboard.
- Estrategias de failover automático.
- Integración con sensores físicos y panel web.
