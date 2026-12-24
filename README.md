# Killa POS · PA2 API SUNAT

Aplicación local para practicar ventas, inventario y facturación electrónica con el servicio oficial SUNAT Beta. La tienda y los cobros son ficticios. El sistema consulta una copia del padrón y puede realizar un envío real al entorno de pruebas. No emite comprobantes tributarios ni procesa pagos bancarios.

## Facturación con SUNAT Beta

El cajero registra la venta y elige **Enviar a SUNAT Beta**. El módulo [sunat.py](sunat.py) prepara un XML UBL 2.1 firmado, comprime el archivo y lo transmite mediante SOAP. La operación `sendBill` devuelve una constancia de recepción (CDR) en la misma llamada.

| Documento | Dato que se puede comprobar |
|---|---|
| [Factura XML](evidencias/20123456789-01-F001-1.xml) | `ID` F001-1 y `PayableAmount` 396.00 PEN |
| [CDR original](evidencias/R-20123456789-01-F001-1.zip) | `ReferenceID` F001-1 y `ResponseCode` 0 |
| [Registro del intento](evidencias/intentos.json) | 481 ms para el envío de ejemplo |

Para revisar ambas partes sin transmitir otra factura, inicia la demostración y abre **Facturación → Ver factura → Ver intercambio XML**.

## Inicio rápido

Clona este repositorio o abre la carpeta KillaPOS del ZIP académico. Trabaja en el directorio que contiene app.py. Instala Python 3.12 de 64 bits con pip y soporte de entornos virtuales. En Windows, activa la opción de añadir Python al PATH. La primera ejecución necesita internet para instalar las dependencias en .venv. Las siguientes pueden funcionar sin red salvo las funciones en línea de SUNAT.

| Entorno | Caja con ejemplos | Caja independiente sin ventas iniciales |
|---|---|---|
| Windows | Doble clic en Demostracion.bat | Doble clic en Iniciar.bat |
| Linux o macOS | `bash iniciar.sh --demo` | `bash iniciar.sh` |

El navegador abre [Killa POS](http://127.0.0.1:5078). Si no se abre automáticamente, ingresa al enlace. Mantén abierta la terminal y pulsa Ctrl+C para detener el servidor antes de cambiar de modo. Solo se usa una instancia en el puerto 5078. La aplicación está diseñada para uso local.

Si el sistema no incluye venv, instala el componente de entornos virtuales de Python. También puedes ejecutar estos pasos en la carpeta KillaPOS con Python 3.12.

```bash
python -m venv .venv
# Linux y macOS
source .venv/bin/activate
# En Windows con cmd usa .venv\Scripts\activate.bat en lugar de source
python -m pip install -r requirements.txt
python app.py --demo --abrir
```

## Una venta de principio a fin

1. En **Caja** añade unos audífonos Orbit, dos unidades de Mouse inalámbrico y un Hub USB-C 6 en 1. El total debe ser S/ 396,00, incluida la base de S/ 335,60 y el impuesto de S/ 60,40.
2. Selecciona **Factura SUNAT** y pulsa **Consultar RUC**. Elige UNA Puno o ingresa 20145496170. Verifica el ubigeo 210101, el estado y la condición. El botón **Usar en factura** aplica la selección a la venta. Elige Tarjeta. La institución se utiliza solo como ejemplo.
3. En **Reportes → Semana de ejemplo** puedes revisar las 33 ventas iniciales antes de registrar otra operación. La muestra contiene 32 tickets simulados y una factura ficticia aceptada en Beta.
4. Vuelve a Caja y confirma la venta si deseas guardarla. La factura queda pendiente. Desde su detalle puedes descargar el XML firmado o el ZIP. Solo **Enviar a SUNAT Beta** transmite la factura de práctica. Ante una espera o un error revisa la venta guardada.
5. En **Facturación**, filtra por Aceptadas y pulsa **Ver factura** en F001-1. Pulsa **Ver intercambio XML** para comparar el archivo de la caja con la respuesta de SUNAT. Descarga **Factura XML** y **CDR en XML** desde el visor, o usa **CDR** desde el detalle para obtener el ZIP de respuesta original. La constancia identifica F001-1 en ReferenceID y el código 0 en ResponseCode. Estos dos archivos se pueden revisar sin conexión.
6. En **Inventario** puedes agregar un producto o reponer unidades. En Caja, filtra por categoría o pulsa / para escribir un código.

## Imprimir o guardar en PDF

Abre **Ventas → Ver detalle** y selecciona el tamaño. El navegador abre el PDF, que se puede guardar o imprimir. Para papel de 80 mm elige tamaño real y respeta el ancho del rollo. En A4, el comprobante continúa en hojas adicionales cuando la operación incluye muchos artículos. Cada copia toma los datos de la venta guardada y el estado de envío que figura en la caja en ese momento.

| Ejemplo | Formato | Contenido |
|---|---|---|
| T001-1 | Ticket 80 mm | Recibo local de dos artículos por S/ 418,50 |
| F001-1 | Factura A4 | Emisor, cliente, cantidades, importes, estado y nombre de la CDR |
| F001-1 | Ticket 80 mm | Copia compacta de la misma factura |

El ZIP académico incluye los tres ejemplos en la carpeta Comprobantes. En la aplicación puedes generarlos desde el detalle de cada venta. El PDF es una representación impresa. La API recibe el XML firmado dentro de un ZIP.

## Cómo comprobar la comunicación con SUNAT

| Acción | Operación remota | Evidencia incluida |
|---|---|---|
| Comprobar conexión | GET de billService?wsdl | billService.wsdl y conexion.json con HTTP 200, 868 ms y las cinco operaciones publicadas |
| Enviar a SUNAT Beta | POST de billService con SOAPAction urn:sendBill | XML firmado, ZIP de F001-1, intento de 481 ms en intentos.json y CDR original R-20123456789-01-F001-1.zip |
| Abrir CDR | Lectura del archivo guardado | ReferenceID F001-1 y ResponseCode 0 en el XML de respuesta |

El panel muestra la última comprobación de la sesión. Puedes repetirla sin crear una venta. Los dos tiempos proceden de operaciones distintas efectuadas el 23/12/2026. La aplicación conserva la constancia de la factura de referencia en la base de ejemplo. Un WSDL accesible confirma la publicación del contrato. La aceptación de una factura requiere su propia CDR.

El código de sunat.enviar empaqueta el XML, lo codifica en Base64 y construye el sobre SOAP. La función sunat.analizar lee applicationResponse y coteja el destinatario y el número. El caso test_sobre_sendbill verifica el contenido enviado usando un transporte simulado y la respuesta archivada. El programa solo inicia una transmisión al pulsar el botón de envío.

## Alcance y decisiones

- El servicio SOAP sendBill se conecta exclusivamente a [SUNAT Beta](https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService?wsdl) por HTTPS. La [guía de uso de SUNAT](https://cpe.sunat.gob.pe/noticias/servicio-beta-para-realizar-pruebas-ubl-21) limita el servicio a validación de estructuras y excluye envíos masivos. No hay reintentos automáticos.
- La solicitud envía emisor ficticio, identificación del cliente y detalle del pedido en un XML firmado y comprimido. Se emplean el usuario de laboratorio MODDATOS y una identidad temporal autofirmada generada al arrancar. No ingreses claves SOL, certificados productivos ni transacciones reales.
- Una CDR se abre en memoria. Se comprueban su formato, el RUC receptor, la referencia y el código. La aplicación conserva el ZIP recibido, sin certificar la firma de SUNAT. Los estados locales son Local, Pendiente, Enviando, Sin confirmar, Aceptada y Rechazada. Un fallo de red o SOAP queda sin confirmar. El servicio externo podría haber recibido la solicitud antes de perder la conexión.
- El control de duplicados usa una clave de operación. Una repetición idéntica devuelve la venta previa. Reenviar un documento guardado no modifica stock. Registrar un nuevo pedido con otra clave sí crea una venta nueva.
- Solo se consideran productos gravados con tasa total del 18 %, con precios en soles, cantidades enteras y pago al contado. El importe se calcula por línea en céntimos. El reporte incluye todas las ventas registradas localmente, independientemente de su estado remoto.
- La implementación en Python y la interfaz local se entregan con su código fuente. Los recursos de Inter y Lucide se distribuyen con sus licencias en static. Las ilustraciones del catálogo son SVG locales.

## Archivos y datos

| Ruta | Función |
|---|---|
| app.py | Servidor Flask, rutas, inventario y transacciones SQLite |
| sunat.py | XML UBL 2.1, firma, comprobación, envío SOAP y lectura de la CDR |
| comprobantes.py | Documentos PDF de 80 mm y A4 con ReportLab |
| consulta.py | Lectura y comparación de la ficha aportada por el usuario |
| extension_sunat/ | Extensión opcional para el traslado de la ficha visible |
| padron.py | Índice nacional y búsqueda por RUC con prefijo 20 |
| experimento.py | Revisión por bloques con uno, dos y cuatro procesos |
| static/ | Interfaz, gráficos, fuentes, iconos e ilustraciones |
| datos/muestra.zip | Muestra de siete RUC incluida con el código |
| datos/juridicas.zip | Índice nacional opcional, incluido en el ZIP académico |
| datos/ejemplo.sqlite | Plantilla de solo lectura para la demostración |
| datos/demostracion.sqlite | Copia modificable creada al iniciar el modo demo |
| datos/caja.sqlite | Base independiente creada al iniciar la caja limpia |
| evidencias/ | Factura de prueba, constancia, contrato WSDL y registros de la integración |

Para restaurar la demo, cierra el servidor, conserva una copia de datos/demostracion.sqlite con otro nombre fuera de la carpeta y vuelve a iniciar el modo demo sin ese archivo. El programa copiará de nuevo la plantilla. Para presentar los resultados históricos utiliza la base de ejemplo original y el padrón incluido.

## Padrón de RUC

En GitHub se incluyen siete RUC de ejemplo. Los cuatro accesos rápidos de la caja, la factura de prueba y los ensayos automatizados funcionan con esa muestra. El programa prioriza datos/juridicas.zip si existe. Para repetir las mediciones nacionales copia ese archivo desde la entrega académica o genera un índice usando el procedimiento siguiente. Reinicia el programa al cambiar de archivo.

El índice de la entrega del 23/12/2026 contiene 2 393 478 filas nacionales del [padrón reducido oficial](https://www.sunat.gob.pe/descargaPRR/mrc137_padron_reducido.html), seleccionadas por prefijo 20. Conserva RUC, razón social, estado, condición y ubigeo. En el proceso de lectura se normaliza el delimitador escapado de tres nombres. Las búsquedas son locales y no consultan el estado en tiempo real. La caja admite como clientes de factura a registros activos y habidos por decisión del ejercicio.

Para cambiar el corte, detén el servidor, respalda datos/juridicas.zip y descarga el [ZIP oficial nacional](https://www2.sunat.gob.pe/padron_reducido_ruc.zip) fuera de la carpeta de entrega. Con el entorno activado, ejecuta el comando siguiente, sustituyendo el archivo y la fecha por los del nuevo corte. Requiere espacio para el archivo nacional y memoria para ordenar las filas. El ZIP nacional completo se excluye de la entrega.

```bash
python padron.py /ruta/padron_reducido_ruc.zip 2026-12-23
```

## Consulta asistida en el portal oficial

En **Caja → Consultar RUC → Portal SUNAT**, escribe un RUC 20 y pulsa **Preparar** o elige un ejemplo. Copia el número y pulsa **Abrir SUNAT**. Completa la verificación que solicite el portal y pulsa Buscar. En la ficha copia el texto con etiquetas desde Número de RUC hasta el valor de Condición del Contribuyente, incluido. Pégalo en la caja y pulsa **Comparar datos**.

Como opción, en Chrome o Edge abre `chrome://extensions` o `edge://extensions`, activa el modo de desarrollador, pulsa **Cargar descomprimida** y selecciona KillaPOS/extension_sunat. Recarga la caja en el puerto 5078. La indicación **Extensión activa** aparece al preparar el RUC. Abre el portal desde la caja, completa la búsqueda y pulsa **Comparar en Killa POS** si se reconoce la ficha. El vínculo entre pestañas vence a los cinco minutos. Puedes desactivar o eliminar la extensión después de la práctica.

La extensión ayuda al operador y no envía formularios. Si cambia la página o falta el botón, utiliza el pegado manual. El portal solicitó verificación HTTP 403 en el equipo de prueba. Se comprobó el flujo de ambas modalidades en Chromium con una página de ensayo. El archivo evidencias/ficha_ejemplo.txt contiene texto sintético que se puede pegar para practicar con 20145496170. Al sustituir HABIDO por NO HABIDO se observa el bloqueo por discrepancia.

La comparación revisa RUC, nombre, estado y condición. Si falta la fila local o difieren los datos, no se habilita esa selección. El comprobante conserva el canal utilizado y la fecha de corte. El texto aportado no acredita su procedencia. La caja no automatiza las verificaciones de la web. Esta función es independiente de la API de facturación.

## Pruebas y procesamiento paralelo

Activa el entorno de instalación y ejecuta desde KillaPOS.

```bash
python -m unittest -v
python experimento.py
```

Las 42 pruebas utilizan bases temporales y no llaman a SUNAT. La prueba de concurrencia lanza 60 solicitudes en ocho hilos contra un saldo de 45. El experimento paralelo valida el dígito de control y acumula conteos en bloques independientes. Escribe medicion/tiempos.csv y medicion/resultado.json. Las tres rondas cambian el orden de ejecución. La entrega académica conserva las mediciones originales en evidencias. Cuando se usa la muestra, el experimento cuenta solo siete filas. La duración depende del equipo.

## API local

Las solicitudes POST requieren JSON y se atienden en el mismo origen. Los campos monetarios de la API se expresan en céntimos. Las rutas de descarga devuelven archivos.

| Método | Ruta | Uso |
|---|---|---|
| GET | /api/caja | Productos, historial y metadatos del corte |
| POST | /api/sunat/comprobar | Consulta pública del WSDL oficial con cuerpo `{}` |
| GET | /api/ruc/20145496170 | Ficha del índice local |
| POST | /api/ruc/comparar | Recibe ruc, texto y canal (pegado o extension). Si coinciden los campos, devuelve un pase para la venta |
| POST | /api/productos | Crear con sku, nombre, categoria, precio y stock, o reponer con sku e ingreso |
| POST | /api/ventas | Registrar el pedido identificado por clave |
| POST | /api/ventas/{id}/enviar | Envío manual con cuerpo {}. El id identifica una factura pendiente o sin confirmar |
| GET | /api/ventas/{id}/pdf/a4 | Copia en papel A4 |
| GET | /api/ventas/{id}/pdf/80mm | Copia para impresora de 80 mm |
| GET | /api/ventas/1/intentos | Historial de transmisiones |
| GET | /api/ventas/1/xml | XML de la factura |
| GET | /api/ventas/1/zip | Factura comprimida |
| GET | /api/ventas/1/cdr-xml | XML original extraído de la CDR |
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
