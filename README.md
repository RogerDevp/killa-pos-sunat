# Killa POS · PA2 API SUNAT

Roger Golber Mamani Panca · Computación Paralela y Distribuida · Grupo A  
Universidad Nacional del Altiplano de Puno · 23 de diciembre de 2026

Aplicación local para practicar ventas, inventario y facturación electrónica con el servicio oficial SUNAT Beta. La tienda y los cobros son ficticios. El sistema consulta una copia del padrón y puede realizar un envío real al entorno de pruebas. No emite comprobantes tributarios ni procesa pagos bancarios.

## Evidencia del trabajo

El [informe en PDF](Informe_Killa_POS.pdf) presenta la factura F001-1 de S/ 396,00. Para ver el código del envío consulta [sunat.py](sunat.py). La [respuesta archivada](evidencias/R-20123456789-01-F001-1.zip) contiene el XML de la constancia de recepción.

Este repositorio compacto incluye las siete entidades necesarias para los ejemplos del informe y los accesos rápidos de la caja. El paquete académico completo incorpora el índice nacional que se empleó en las mediciones. Para reproducirlas coloca el archivo datos/juridicas.zip de la entrega completa antes de iniciar el programa.

## Inicio rápido

Descomprime todo el ZIP y entra en la carpeta KillaPOS. Instala Python 3.12 de 64 bits con pip y soporte de entornos virtuales. En Windows, activa la opción de añadir Python al PATH. La primera ejecución necesita internet para instalar las dependencias en .venv. Las siguientes pueden funcionar sin red salvo el envío a SUNAT.

| Entorno | Caja con ejemplos | Caja independiente sin ventas iniciales |
|---|---|---|
| Windows | Doble clic en Demostracion.bat | Doble clic en Iniciar.bat |
| Linux o macOS | `bash iniciar.sh --demo` | `bash iniciar.sh` |

El navegador abre [Killa POS](http://127.0.0.1:5077). Si no se abre automáticamente, ingresa al enlace. Mantén abierta la terminal y pulsa Ctrl+C para detener el servidor antes de cambiar de modo. Solo se usa una instancia en el puerto 5077. La aplicación está diseñada para uso local.

Si el sistema no incluye venv, instala el componente de entornos virtuales de Python. También puedes ejecutar estos pasos en la carpeta KillaPOS con Python 3.12.

```bash
python -m venv .venv
# Linux y macOS
source .venv/bin/activate
# En Windows con cmd usa .venv\Scripts\activate.bat en lugar de source
python -m pip install -r requirements.txt
python app.py --demo --abrir
```

## Demostración de cinco minutos

1. Abre **Ventas**, filtra por **Aceptada** y revisa **F001-1**. Descarga el XML y la CDR archivada. La constancia contiene ReferenceID igual a F001-1 y ResponseCode igual a 0. Así se puede presentar el resultado de SUNAT aun sin conexión.
2. Abre **Caja** y elige **Consultar RUC**. Usa el ejemplo UNAP o escribe 20145496170. Verifica el ubigeo 210101, el estado y la condición. El botón **Usar en factura** aplica la selección a la venta. Este caso no implica una compra de la institución.
3. Añade un audífono Orbit, dos unidades de mouse inalámbrico y un hub USB-C. El total debe ser S/ 396,00. Comprueba la base de S/ 335,60 y el impuesto de S/ 60,40.
4. Para conservar el reporte original, revisa **Reportes → Semana de ejemplo** antes de registrar otra venta. La muestra contiene 32 tickets simulados y una factura ficticia aceptada en Beta. Puedes cambiar el periodo o descargar todas las operaciones desde Ventas.
5. Confirma una venta. El ticket es local. La factura queda pendiente y permite descargar XML, ZIP e imprimir el resumen. Solo **Enviar a SUNAT Beta** transmite los datos. Usa únicamente datos de práctica. Ante una espera o error revisa la venta guardada, sin repetir el cobro.
6. En **Inventario** agrega un producto o repón unidades. En Caja puedes filtrar por categoría y pulsar / para escribir el código.

## Alcance y decisiones

- El servicio SOAP sendBill se conecta exclusivamente a [SUNAT Beta](https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService?wsdl) por HTTPS. La [guía de uso de SUNAT](https://cpe.sunat.gob.pe/noticias/servicio-beta-para-realizar-pruebas-ubl-21) limita el servicio a validación de estructuras y excluye envíos masivos. No hay reintentos automáticos.
- La solicitud envía emisor ficticio, identificación del cliente y detalle del pedido en un XML firmado y comprimido. Se emplean el usuario de laboratorio MODDATOS y una identidad temporal autofirmada generada al arrancar. No ingreses claves SOL, certificados productivos ni transacciones reales.
- Una CDR se abre en memoria. Se comprueban su formato, el RUC receptor, la referencia y el código. La aplicación conserva el ZIP recibido, sin certificar la firma de SUNAT. Los estados locales son Local, Pendiente, Enviando, Sin confirmar, Aceptada y Rechazada. Un fallo de red o SOAP queda sin confirmar. El servicio externo podría haber recibido la solicitud antes de perder la conexión.
- El control de duplicados usa una clave de operación. Una repetición idéntica devuelve la venta previa. Reenviar un documento guardado no modifica stock. Registrar un nuevo pedido con otra clave sí crea una venta nueva.
- Solo se consideran productos gravados con tasa total del 18 %, con precios en soles, cantidades enteras y pago al contado. El importe se calcula por línea en céntimos. El reporte incluye todas las ventas registradas localmente, independientemente de su estado remoto.
- El ejemplo PHP de la práctica orientó el flujo XML, firma, ZIP, SOAP y CDR. La implementación en Python y la interfaz local se entregan con su código fuente. Los recursos de Inter y Lucide se distribuyen con sus licencias en static. Las ilustraciones del catálogo son SVG locales.

## Archivos y datos

| Ruta | Función |
|---|---|
| app.py | Servidor Flask, rutas, inventario y transacciones SQLite |
| sunat.py | XML UBL 2.1, firma, comprobación, envío SOAP y lectura de la CDR |
| padron.py | Índice nacional y búsqueda por RUC con prefijo 20 |
| experimento.py | Revisión por bloques con uno, dos y cuatro procesos |
| static/ | Interfaz, gráficos, fuentes, iconos e ilustraciones |
| datos/juridicas.zip | Índice ya preparado. Debe mantenerse comprimido |
| datos/ejemplo.sqlite | Plantilla de solo lectura para la demostración |
| datos/demostracion.sqlite | Copia modificable creada al iniciar el modo demo |
| datos/caja.sqlite | Base independiente creada al iniciar la caja limpia |
| evidencias/ | XML, ZIP, CDR, intentos, pruebas, tiempos y ventas exportadas |

Para restaurar la demo, cierra el servidor, conserva una copia de datos/demostracion.sqlite con otro nombre fuera de la carpeta y vuelve a iniciar el modo demo sin ese archivo. El programa copiará de nuevo la plantilla. Para presentar los resultados históricos utiliza la base de ejemplo original y el padrón incluido.

## Padrón de RUC

El índice nacional de la entrega completa del 23/12/2026 contiene 2 393 478 filas nacionales del [padrón reducido oficial](https://www.sunat.gob.pe/descargaPRR/mrc137_padron_reducido.html), seleccionadas por prefijo 20. Conserva RUC, razón social, estado, condición y ubigeo. En el proceso de lectura se normaliza el delimitador escapado de tres nombres. Las búsquedas son locales y no consultan el estado en tiempo real. La caja admite como clientes de factura a registros activos y habidos por decisión del ejercicio.

Para cambiar el corte, detén el servidor, respalda datos/juridicas.zip y descarga el [ZIP oficial nacional](https://www2.sunat.gob.pe/padron_reducido_ruc.zip) fuera de la carpeta de entrega. Con el entorno activado, ejecuta el comando siguiente, sustituyendo el archivo y la fecha por los del nuevo corte. Requiere espacio para el archivo nacional y memoria para ordenar las filas. El ZIP nacional completo se excluye de la entrega.

```bash
python padron.py /ruta/padron_reducido_ruc.zip 2026-12-23
```

## Pruebas y procesamiento paralelo

Activa el entorno de instalación y ejecuta desde KillaPOS.

```bash
python -m unittest -v
python experimento.py
```

Las 19 pruebas utilizan bases temporales y no llaman a SUNAT. La prueba de concurrencia lanza 60 solicitudes en ocho hilos contra un saldo de 45. El experimento paralelo valida el dígito de control y acumula conteos en bloques independientes. Escribe medicion/tiempos.csv y medicion/resultado.json. Las tres rondas cambian el orden de ejecución. Se conservan los resultados originales en evidencias. La duración depende del equipo.

## API local

Las solicitudes POST requieren JSON y se atienden en el mismo origen. Los campos monetarios de la API se expresan en céntimos. Las rutas de descarga devuelven archivos.

| Método | Ruta | Uso |
|---|---|---|
| GET | /api/caja | Productos, historial y metadatos del corte |
| GET | /api/ruc/20145496170 | Ficha del RUC |
| POST | /api/productos | Crear con sku, nombre, categoria, precio y stock, o reponer con sku e ingreso |
| POST | /api/ventas | Registrar el pedido identificado por clave |
| POST | /api/ventas/1/enviar | Envío manual de la factura interna 1 con cuerpo {} |
| GET | /api/ventas/1/intentos | Historial de transmisiones |
| GET | /api/ventas/1/xml | XML de la factura |
| GET | /api/ventas/1/zip | Factura comprimida |
| GET | /api/ventas/1/cdr | ZIP de la constancia cuando esté disponible |
| GET | /api/ventas.csv | Exportación para hoja de cálculo |

Ejemplo de cuerpo para registrar una factura sin transmitirla a SUNAT.

```json
{
  "clave": "operacion-aula-001",
  "tipo": "Factura",
  "ruc": "20145496170",
  "pago": "Tarjeta",
  "items": {"AU01": 1, "PE01": 2, "AC01": 1}
}
```

## Figuras del informe

Con Cairo instalado, ejecuta `python -m pip install CairoSVG==2.9.1` en tu entorno y luego `python Graficos/generar.py`. Las figuras se guardarán en Graficos/figuras. Los tiempos proceden del índice nacional y se conservan en evidencias. Las capturas de los ejemplos oficiales de boleta y factura se acreditan en las páginas 10 y 11 del informe.
