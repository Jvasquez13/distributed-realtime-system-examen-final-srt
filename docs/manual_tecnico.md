# Manual técnico

## Descripción general
Este sistema implementa un flujo de procesamiento en tiempo real para lecturas de humedad del suelo. El objetivo es simular una solución para agricultura inteligente con capacidad de procesar eventos concurrentes, mantener consistencia transaccional y generar alertas accionables.

## Módulos
- `models.py`: modelos del dominio.
- `event_bus.py`: cola asíncrona para eventos.
- `database.py`: persistencia y transacciones.
- `analytics.py`: media móvil y tendencia.
- `alerting.py`: reglas de negocio.
- `simulator.py`: sensores concurrentes.
- `service.py`: orquestación.
- `cli.py`: punto de entrada para demo.

## Decisiones técnicas
- **SQLite + WAL:** suficiente para una entrega académica, simple de ejecutar y robusta bajo concurrencia moderada.
- **asyncio.Queue:** demuestra manejo de eventos y desacoplamiento entre producción y consumo.
- **Ventana deslizante:** evita recorrer todo el historial para detectar tendencias.
- **Transacción lectura+alerta:** asegura atomicidad.

## Criterios de calidad
- Código modular.
- Docstrings breves y útiles.
- Validación de entradas.
- Pruebas automáticas en `tests/`.
