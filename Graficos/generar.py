"""Diagramas y gráficas del informe de Killa POS. Ejecutar con Python y CairoSVG.
Los datos cuantitativos se leen de la evidencia situada junto a este directorio.
"""
from pathlib import Path
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from decimal import Decimal
from math import pi,cos,sin,atan2
import json,csv
import cairosvg

home=Path(__file__).resolve().parent
evi=home.parent/'evidencias'
out=home/'figuras';out.mkdir(exist_ok=True)
res=json.loads((evi/'resultado.json').read_text())
casos={e['caso']:e['respuesta'] for e in json.loads((home/'consultas.json').read_text(encoding='utf8'))}
xml=ET.parse(next(evi.glob('*.xml'))).getroot()
with ZipFile(next(evi.glob('R-*.zip'))) as z:
    cdr=ET.fromstring(z.read(next(n for n in z.namelist() if n.lower().endswith('.xml'))))
ink='#132b49';blue='#2955a4';jade='#006e64';mint='#dff5ef';ice='#e5eefb';light='#f1f5fa';slate='#4c617b'
wire='#8297b0';white='#ffffff';orange='#df9432';gold='#fff0d8';russet='#984816';red='#a43745';pink='#ffeaec'
def fmt(n,k=0):
    return f'{n:,.{k}f}'.replace(',',' ').replace('.',',')
def start():
    global art
    art=[]
def add(s):art.append(s)
def save(name,h,w=1000):
    svg=f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg"><rect width="100%" height="100%" fill="white"/>'+''.join(art)+'</svg>'
    (out/(name+'.svg')).write_text(svg,encoding='utf8')
    cairosvg.svg2png(bytestring=svg.encode(),write_to=str(out/(name+'.png')),scale=2.5)
def txt(x,y,s,size=23,c=ink,bold=False,align='start',mono=False):
    add(f'<text x="{x}" y="{y}" text-anchor="{align}" font-family="{"Liberation Mono" if mono else "Liberation Sans"}" font-weight="{700 if bold else 400}" font-size="{size}" fill="{c}">{escape(str(s))}</text>')
def center(x,y,s,size=23,c=ink,bold=False):txt(x,y,s,size,c,bold,'middle')
def rect(x,y,w,h,c,r=14,border='none'):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{border}" stroke-width="2"/>')
def circle(x,y,r,c):
    add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def path(ps,c=wire,w=3,arr=False,dash=False):
    s=' '.join(str(x)+','+str(y) for x,y in ps)
    add(f'<polyline points="{s}" stroke="{c}" stroke-linecap="round" stroke-linejoin="round" stroke-width="{w}" fill="none" stroke-dasharray="{"8 7" if dash else "none"}"/>')
    if arr:
        (a,b),(x,y)=ps[-2:]
        ang=atan2(y-b,x-a)
        p=[(x,y)]+[(x-14*cos(ang+i),y-14*sin(ang+i)) for i in [-.48,.48]]
        add('<polygon fill="'+c+'" points="'+' '.join(str(a)+','+str(b) for a,b in p)+'"/>')
def arr(*ps,c=slate,dash=False):path(ps,c,3,True,dash)
def card(x,y,w,h,t,u='',bg=light,col=ink,sz=25):
    rect(x,y,w,h,bg)
    center(x+w/2,y+h/2+(-5 if u else 8),t,sz,col,True)
    if u:center(x+w/2,y+h/2+26,u,21,col)
def strip(name,items):
    start()
    w=(1000-(len(items)-1)*14)/len(items)
    for i,(v,t) in enumerate(items):
        x=(w+14)*i
        col=(ink,jade,blue,russet)[i%4]
        rect(x,0,w,108,[light,mint,ice,gold][i%4])
        center(x+w/2,44,v,32,col,True);center(x+w/2,83,t,22,col)
    save(name,108)

# Una venta local y el envío posterior
start()
card(217,8,566,84,'1    Elegir productos y cantidades','El catálogo aporta los precios',ink,white)
arr((500,93),(500,138))
card(217,140,566,78,'2    Elegir el comprobante','La ruta depende del tipo de documento',ice,blue)
for x in [238,762]:
    arr((500,219),(500,249),(x,249),(x,283))
card(11,285,454,87,'Ticket local','Consumidor final',light,ink)
card(535,285,454,87,'Factura','RUC 20 activo y habido',mint,jade)
for x in [238,762]:arr((x,373),(x,420))
card(11,422,454,87,'3A    Guardar el ticket','Descontar las unidades',light,ink)
card(535,422,454,87,'3B    Firmar y guardar el XML','Descontar las unidades',mint,jade)
for x in [238,762]:arr((x,510),(x,571))
card(11,573,454,87,'Fin de la ruta local','Imprimir o consultar en Ventas',ink,white)
card(535,573,454,87,'4    Enviar a SUNAT Beta','Acción manual desde Ventas',jade,white)
arr((762,661),(762,707),(500,707),(500,744),c=jade)
card(200,746,600,84,'5    Revisar la respuesta','Conservar el estado y la CDR si llegó',mint,jade)
save('flujo',840)
strip('cifras',[('F001-1','Factura de prueba'),('S/ 396,00','Cuatro unidades'),('Código 0','Aceptada en Beta')])
# La misma entidad se identifica en el índice y en la API de búsqueda.
start()
rect(0,0,1000,205,ink,17)
for i,(ruta,campo) in enumerate([('muni','nombre'),('gore','nombre')]):
    a=casos[ruta];x=28;y=42+95*i
    txt(x,y,'GET',23,'#75edcd',True);txt(x+70,y,'/api/ruc/'+a['ruc'],23,white,False,'start',True)
    txt(x,y+36,a[campo],22,'#cfdef0')
    txt(969,y,'UBIGEO',19,'#9cb9df',True,'end')
    txt(969,y+36,a['ubigeo'],25,white,True,'end')
path([(28,102),(972,102)],'#3e5773',1.5)
save('solicitudes',205)
start()
for i,name in enumerate(['bcp','bn']):
    r=casos[name]['ruc']; s=sum(int(a)*w for a,w in zip(r,[5,4,3,2,7,6,5,4,3,2]))
    assert (11-s%11)%10==int(r[-1])
    x=i*510
    rect(x,0,490,175,light)
    txt(x+20,36,['BCP','BANCO DE LA NACIÓN'][i],21,slate,True)
    for j,ch in enumerate(r):
        rect(x+20+j*41,56,35,48,jade if j==10 else white,6)
        center(x+37+j*41,89,ch,28,white if j==10 else ink,True)
    txt(x+20,146,'Suma ponderada',22,slate)
    txt(x+465,146,s,25,jade,True,'end')
save('digitos',175)
start()
for i,(name,title,desc) in enumerate([('una','UNA Puno','210101'),('unj','UNAJ','211101')]):
    r=casos[name];assert r['ubigeo']==desc
    x=510*i
    rect(x,0,490,114,light)
    txt(x+22,41,title,24,ink,True)
    txt(x+22,84,r['ruc'],24,slate)
    for j,(lab,v) in enumerate(zip(['Dpto.','Prov.','Dist.'],[desc[:2],desc[2:4],desc[4:]])):
        k=x+240+85*j
        center(k,36,lab,19,slate)
        rect(k-33,48,66,49,mint if j==1 else white,8)
        center(k,82,v,28,jade if j==1 else ink,True)
save('ubigeos',114)
# Validaciones de entrada
start()
for i,(t,u) in enumerate([('Formato y dígito válidos','Corregir el número'),('Registro en el índice','Revisar el corte'),('Activo y habido','Bloquear la selección')]):
    y=7+i*118
    card(0,y,485,75,t,'',ice,blue,25)
    arr((485,y+38),(635,y+38),c=russet)
    center(557,y+27,'No',21,russet,True)
    card(637,y,363,75,u,'',gold,russet,23)
    arr((241,y+76),(241,y+115),c=jade)
    txt(257,y+105,'Sí',20,jade,True)
card(0,361,485,65,'Asignar cliente a la factura','',jade,white)
save('validacion',430)
# Inventario
start()
for i,(lab,valor,co) in enumerate([('Alta','3 ud.',ink),('Reposición','+4 ud.',jade),('Ticket','−1 ud.',blue),('Factura','−2 ud.',blue),('Saldo','4 ud.',jade)]):
    x=i*206
    if i:arr((x-39,56),(x-4,56))
    card(x,0,176,112,valor,lab,co,white,28)
save('inventario',112)
# Componentes del proyecto y recursos
start()
rect(0,0,1000,95,ink)
txt(26,40,'KillaPOS/',30,white,True);txt(26,74,'Código, datos y evidencia reproducible',22,'#c3d3e9')
txt(967,57,'PYTHON  3.12',22,'#7ce0c8',True,'end')
rows=[('app.py','API local y transacciones de caja','Flask · SQLite'),('static/','Catálogo, carrito y reportes','HTML · CSS · JS'),('padron.py','Índice y búsqueda por RUC','ZIP · búsqueda binaria'),('sunat.py','Firma, envío y lectura de la CDR','UBL 2.1 · SOAP'),('datos/','Padrón y bases de la tienda','ZIP · SQLite'),('experimento.py','Revisión del padrón por bloques','Procesos'),('test_killa.py','Pruebas de caja y de integración','unittest'),('evidencias/','Factura, constancia y mediciones','XML · ZIP · CSV')]
path([(31,94),(31,766)],wire,3)
for i,(name,task,tech) in enumerate(rows):
    y=120+i*86
    path([(31,y+35),(72,y+35)],wire,3)
    circle(31,y+35,6,jade)
    rect(72,y,928,70,mint if i in [0,2,3] else light,9)
    txt(91,y+43,name,22,ink,True,'start',True)
    txt(316,y+43,task,22,ink)
    txt(975,y+43,tech,20,jade if i in [0,2,3] else slate,True,'end')
save('estructura',800)
# Dónde se realiza cada operación
start()
rect(0,0,648,556,light);rect(666,0,334,556,mint)
txt(26,47,'EQUIPO LOCAL',23,slate,True);txt(692,47,'SERVICIO EXTERNO',23,jade,True)
card(21,205,232,110,'Navegador','Interfaz de caja',ink,white)
card(364,203,262,114,'app.py','API local · Flask',blue,white)
card(364,80,262,79,'padron.py','Índice local',white,ink)
card(364,400,262,93,'SQLite','Ventas y stock',white,ink)
card(698,203,272,114,'SUNAT Beta','Servicio sendBill',jade,white)
for a,b in [(253,364),(626,698)]:
    arr((a,237),(b-3,237));arr((b,282),(a+3,282),c=jade)
arr((475,203),(475,160));arr((514,159),(514,202),c=jade)
arr((475,318),(475,399));arr((514,400),(514,319),c=jade)
center(140,362,'HTTP local',22,ink,True);center(140,394,'Datos en JSON',21,slate)
center(834,362,'HTTPS · SOAP',22,jade,True);center(834,394,'ZIP en Base64',21,jade)
center(834,447,'Respuesta',22,jade,True);center(834,479,'CDR o fallo SOAP',21,jade)
save('arquitectura',560)
# Valores documentales extraídos del archivo firmado y de la respuesta archivada
start()
rect(0,0,1000,314,ink,16)
txt(32,48,'20123456789-01-F001-1.xml',27,white,True)
txt(960,48,'UBL 2.1',22,'#84e6ce',True,'end')
for i,(field,label) in enumerate([('LineExtensionAmount','Valor de venta'),('TaxAmount','Impuesto'),('PayableAmount','Total de la factura')]):
    v=xml.findtext('.//{*}'+field)
    y=110+78*i
    path([(28,y-37),(972,y-37)],'#3e5773',1.5)
    txt(32,y+10,field,24,'#9fd2ff',False,'start',True)
    txt(512,y+10,label,23,'#d2ddeb')
    txt(967,y+10,v,29,'#89f0d4',True,'end')
save('xml',314)
# Secuencia de mensajes por componente. El eje vertical representa el orden.
start()
xs=[101,355,644,895]
for i,(l,t) in enumerate([('Caja','Navegador'),('app.py','Servidor local'),('sunat.py','Integración'),('SUNAT','Entorno Beta')]):
    x=xs[i]
    card(x-98,4,196,86,l,t,[ink,blue,ink,jade][i],white,24)
    path([(x,92),(x,865)],wire,2,False,True)
def msg(a,b,y,texto,resp=False):
    c=jade if resp else blue
    x1,x2=xs[a],xs[b]
    arr((x1,y),(x2,y),c=c,dash=resp)
    center((x1+x2)/2,y-14,texto,21,c,True)
def paso(y,n,t):
    rect(2,y,996,50,light,8)
    txt(18,y+34,n+'    '+t,23,ink,True)
paso(112,'01','Registrar la venta y producir el documento')
msg(0,1,223,'Confirmar venta')
msg(1,2,287,'Generar y firmar')
msg(2,1,351,'XML verificado',True)
msg(1,0,415,'Factura pendiente',True)
paso(446,'02','Enviar la factura guardada por decisión del operador')
msg(0,1,553,'Solicitar envío')
msg(1,2,613,'Cargar XML')
msg(2,3,673,'sendBill · ZIP')
msg(3,2,733,'CDR en Base64',True)
msg(2,1,793,'Código y ZIP',True)
msg(1,0,853,'Ver resultado',True)
save('secuencia',868)
start()
for i,(t,u) in enumerate([('XML','Firma digital'),('ZIP','Un archivo'),('Base64','Codificación'),('SOAP','Envío HTTPS')]):
    x=i*260
    card(x,0,220,92,t,u,[ice,ice,ice,mint][i],[blue,blue,blue,jade][i])
    if i<3:arr((x+221,46),(x+257,46))
save('paquete',92)
# Constancia de recepción
start()
rect(0,0,430,523,ink,15)
txt(24,49,'CDR  /  SUNAT BETA',23,'#91f7d3',True)
for i,(k,v) in enumerate([('ReferenceID',cdr.findtext('.//{*}ReferenceID')),('ResponseCode',cdr.findtext('.//{*}ResponseCode')),('ResponseDate',cdr.findtext('.//{*}ResponseDate')),('Tiempo local',str(json.loads((evi/'intentos.json').read_text())[0]['ms'])+' ms')]):
    y=81+i*109
    path([(23,y),(407,y)],'#38526f',2)
    txt(24,y+37,k,23,'#ccdbed',False,'start',True)
    txt(24,y+81,v,34,'#85e5c6' if i==1 else white,True)
save('constancia',523,430)
# Máquina de estados
start()
card(65,10,320,86,'Pendiente','XML guardado',ice,blue)
card(615,10,320,86,'Enviando','Solicitud en curso',ink,white)
arr((386,53),(611,53));center(498,39,'Enviar',22,blue,True)
arr((774,98),(774,152),(500,152),(500,207))
card(269,210,462,77,'¿La CDR corresponde?','RUC y referencia coinciden',light,ink)
arr((500,289),(500,326),(218,326),(218,383))
arr((500,289),(500,326),(786,326),(786,383))
txt(235,363,'Sí',23,jade,True);txt(805,363,'No / sin CDR',22,russet,True)
card(8,385,420,81,'Leer ResponseCode','Código numérico válido',ice,blue)
card(575,385,423,81,'Sin confirmar','Revisar la causa del fallo',gold,russet)
arr((215,467),(215,507),(113,507),(113,570),c=jade)
arr((215,467),(215,507),(371,507),(371,570),c=red)
txt(128,544,'0',21,jade,True);txt(384,544,'Otro',21,red,True)
card(0,573,225,69,'Aceptada','',jade,white)
card(255,573,230,69,'Rechazada','',pink,red)
arr((786,467),(786,571),c=russet,dash=True)
card(575,573,423,69,'Reintento manual','',gold,russet,24)
arr((785,644),(785,684),(1016,684),(1016,53),(938,53),c=russet,dash=True)
save('estados',705,1028)
# Resumen de la semana de muestra
ventas=list(csv.DictReader((evi/'ventas_demo.csv').open(encoding='utf-8-sig'),delimiter=';'))
start()
total=sum(Decimal(r['Total PEN']) for r in ventas)
centros=[('Efectivo',jade),('Tarjeta',blue),('Yape',orange)]
rect(0,0,1000,236,light)
x=30
for i,(k,c) in enumerate(centros):
    s=sum(Decimal(r['Total PEN']) for r in ventas if r['Pago']==k)
    w=940*float(s/total)
    rect(x,34,w-3,56,c,4)
    center(x+w/2,71,fmt(s/total*100,1)+' %',25,white if i<2 else ink,True)
    x+=w
    u=30+i*320
    txt(u,144,k,23,slate)
    txt(u,193,'S/ '+fmt(s,2),32,ink,True)
save('pagos',236)
# Recuento del padrón por departamento
d=res['conteo'];p=d['puno'];v=[d['puno_BAJA DE OFICIO'],d['puno_ACTIVO'],d['puno_SUSPENSION TEMPORAL']]
v.append(p-sum(v))
start()
off=0
for i,(a,t,c) in enumerate(zip(v,['Baja de oficio','Activo','Suspensión temporal','Otros estados'],[ink,jade,orange,'#9bacc4'])):
    length=2*pi*145*a/p
    add(f'<circle cx="206" cy="207" r="145" transform="rotate(-90 206 207)" fill="none" stroke="{c}" stroke-width="65" stroke-dasharray="{length-3} 2000" stroke-dashoffset="{-off}"/>')
    off+=length
    y=113+i*78
    rect(428,y-19,18,18,c,4);txt(463,y,t,22)
    txt(812,y,fmt(a),23,ink,True,'end')
    txt(982,y,fmt(a*100/p,2)+' %',23,ink,True,'end')
    path([(428,y+21),(982,y+21)],'#e3e9f1',2)
center(206,206,fmt(p),43,ink,True);center(206,245,'RUC 20 · Puno',23,slate)
for x,t in [(463,'Estado'),(812,'Registros'),(982,'Proporción')]:txt(x,50,t,21,slate,True,'start' if x==463 else 'end')
save('puno',420)
start()
for i,(m,n) in enumerate([('Perú · RUC 20',d['total']),('Puno',p),('Activos',d['puno_ACTIVO']),('Activos y habidos',d['habilitados_puno'])]):
    x=260*i
    if i:arr((x-38,60),(x-3,60))
    card(x,1,220,118,fmt(n),m,[ink,blue,ice,mint][i],[white,white,blue,jade][i],31)
save('filtro',120)
# Ejemplo de orden de acceso y saldo ante dos operaciones
start()
txt(1,38,'ÚLTIMA UNIDAD DISPONIBLE',23,slate,True)
arr((414,30),(989,30))
for i,label in enumerate(['Pedido A','Pedido B','Saldo']):
    center(77,122+i*96,label,24,ink,True)
for i,(x,w,t,col,bg) in enumerate([(167,279,'Lee 1 y descuenta',jade,mint),(450,219,'Confirma',white,jade)]):
    card(x,80,w,68,t,'',bg,col,23)
card(167,176,502,68,'Espera la escritura de A','',light,slate,23)
card(675,176,325,68,'Lee 0 y se rechaza','',gold,russet,23)
path([(168,285),(559,285),(559,331),(992,331)],jade,5)
circle(559,285,7,jade);circle(559,331,7,jade)
txt(170,274,'1 unidad',21,jade,True);txt(982,313,'0 unidades',21,jade,True,'end')
save('orden',353)
start()
txt(0,34,'60 solicitudes',27,ink,True);txt(998,34,'8 hilos  /  45 unidades de partida',22,slate,True,'end')
rect(0,64,744,70,jade,9);rect(750,64,250,70,ink,9)
center(372,109,'45 registradas   ·   75 %',26,white,True);center(875,109,'15   ·   25 %',25,white,True)
txt(0,187,'45 números únicos',24,jade,True);txt(998,187,'15 sin stock',24,ink,True,'end')
save('concurrente',196)
# Procesamiento por bloques
start()
card(110,0,780,89,'585 bloques comprimidos','2 393 478 registros con prefijo 20',ink,white)
for i in range(4):
    x=122+i*252
    arr((500,90),(500,131),(x,131),(x,181))
    card(x-114,184,228,95,'Proceso '+str(i+1),str(len(range(i,585,4)))+' bloques',ice,blue)
    for j in range(3):
        rect(x-99,297+62*j,198,47,light,7)
        center(x,328+62*j,'Bloque '+str(i+1+j*4),22,ink,True)
    center(x,510,'···',32,slate,True)
    card(x-114,535,228,87,'Conteo '+str(i+1),'Parcial',mint,jade)
    path([(x,623),(x,675),(500,675)],jade,3)
arr((500,675),(500,716),c=jade)
card(125,720,750,91,'Sumar resultados y comprobar igualdad','La comparación se repite en las nueve ejecuciones',jade,white)
save('procesos',820)
start()
txt(0,30,'Mediana en segundos',24,slate,True);txt(988,30,'Aceleración',23,slate,True,'end')
for i in range(6):
    x=172+i*121
    path([(x,57),(x,342)],'#dae2ed',2)
    center(x,375,i,22,slate)
for i,n in enumerate([1,2,4]):
    t=res['mediana'][str(n)];a=res['aceleracion'][str(n)];y=75+i*96
    txt(0,y+35,str(n)+(' proceso' if n==1 else ' procesos'),23,ink,True)
    rect(172,y,121*t,53,[ink,blue,jade][i],6)
    txt(185+121*t,y+35,fmt(t,3),23,ink,True)
    rect(855,y,130,53,mint);center(920,y+35,fmt(a,2)+'×',25,jade,True)
save('tiempo',389)
# Agrupación de las pruebas por componente
start()
for i,(tema,n) in enumerate([('Caja e inventario',6),('XML y servicio web',5),('Consulta RUC',3),('Concurrencia',3),('CSV y control de origen',2)]):
    y=10+64*i
    txt(1,y+30,tema,23,ink,True)
    for j in range(6):rect(335+98*j,y,89,42,jade if j<n else light,7)
    txt(986,y+30,n,26,ink,True,'end')
save('pruebas',331)
print('Figuras escritas en',out)

# Dos XML vinculados por su número de factura
folio=xml.findtext('{*}ID')
respuesta=cdr.find('.//{*}DocumentResponse/{*}Response')
assert folio==respuesta.findtext('{*}ReferenceID')
total=xml.findtext('.//{*}PayableAmount')
start()
for fila,(title,color,items) in enumerate([
    ('1    Factura emitida por Killa POS',ink,[
        ('ID',folio),('IssueDate',xml.findtext('{*}IssueDate')),('PayableAmount currencyID="PEN"',total)]),
    ('2    Respuesta de SUNAT Beta',jade,[
        ('ReferenceID',folio),('ResponseCode',respuesta.findtext('{*}ResponseCode')),
        ('Description',respuesta.findtext('{*}Description'))])]):
    y=295*fila
    rect(0,y,1000,267 if fila else 235,light,18)
    rect(0,y,1000,68,color,11)
    txt(26,y+45,title,30,white,True)
    for n,(k,v) in enumerate(items):
        col=jade if n==0 else ink
        j=k.split()[0]
        s=f'<cbc:{k}>{v}</cbc:{j}>'
        if j=='Description':
            txt(23,y+200,'<cbc:Description>',23,ink,False,'start',True)
            txt(23,y+230,'  '+v+'</cbc:Description>',23,ink,False,'start',True)
        else:
            txt(23,y+112+n*44,s,24,col,n==0,'start',True)
arr((500,243),(500,287),c=jade)
save('documentos',564)
# Hoja de lectura de la factura firmada, con datos extraídos del XML original
start()
rect(1,1,998,976,white,13,wire)
rect(12,13,976,81,ink,8)
txt(37,65,'Killa POS',39,white,True)
txt(959,64,'FACTURA DE PRUEBA   /   '+folio,28,white,True,'end')
def get(key):return xml.findtext('.//{*}'+key)
for i,(who,key) in enumerate([('Emisor','AccountingSupplierParty'),('Cliente de ejemplo','AccountingCustomerParty')]):
 node=xml.find('{*}'+key)
 yy=120+109*i
 txt(33,yy+15,who,23,slate)
 txt(33,yy+54,node.findtext('.//{*}RegistrationName'),26,ink,True)
 txt(966,yy+54,'RUC  '+node.findtext('.//{*}ID'),25,ink,False,'end')
 path([(33,yy+82),(965,yy+82)],wire,1)
txt(33,362,'Emisión   '+xml.findtext('{*}IssueDate')+'   ·   '+xml.findtext('{*}IssueTime'),24,ink)
txt(967,362,'Contado     /     Soles (PEN)',24,ink,False,'end')
rect(22,390,956,64,ice,7)
for x,s in zip([40,501,732,960],['Producto','Unidades','P. unitario','Importe']):
 txt(x,431,s,26,ink,True,'start' if x==40 else 'end')
for i,l in enumerate(xml.findall('{*}InvoiceLine')):
 cant=int(l.findtext('{*}InvoicedQuantity'));pu=Decimal(l.findtext('.//{*}PriceAmount'))
 for x,s in zip([40,501,732,960],[l.findtext('.//{*}Description'),str(cant),fmt(pu,2),fmt(cant*pu,2)]):
    txt(x,502+58*i,s,26,ink,False,'start' if x==40 else 'end')
path([(30,647),(971,647)],wire,2)
for i,(s,v) in enumerate([('Valor de venta',get('LineExtensionAmount')),('IGV del 18 %',get('TaxAmount')),('Total a pagar',total)]):
 if i==2:rect(505,777,470,68,mint)
 txt(530,699+i*61,s,27,ink,i==2)
 txt(960,699+i*61,'S/ '+v.replace('.',','),29,jade,i==2,'end')
txt(40,707,'F001-1',37,ink,True)
txt(40,751,'Aceptada en SUNAT Beta',27,jade,True)
txt(40,793,'Código de respuesta   '+respuesta.findtext('{*}ResponseCode'),24,ink)
rect(23,880,954,71,light,7)
center(500,925,'Ejercicio académico   ·   Sin valor tributario',27,ink,True)
save('impresion',980)
cairosvg.svg2pdf(url=str(out/'impresion.svg'),write_to=str(out/'Factura_F001-1.pdf'),output_width=595,output_height=583.1)
