# Descripción de la base de datos
## Minimarket "Santiago"

Cada tabla guarda una sola cosa del minimarket. Los atributos están ahí porque una venta, un lote o un cierre se tienen que poder reconstruir después sin mirar el precio o el stock de hoy.

El mostrador no tiene lector de barras ni fotos de producto. El cajero busca por `Nombre` o por `Barcode` y elige el artículo en una grilla. `CATEGORIA` aparece como una fila de tipos encima de la grilla (lácteos, abarrotes, snacks, papelería, limpieza). Esa pantalla no agrega tablas: un producto sigue perteneciendo a una sola categoría, y el stock que se muestra es la suma de `Cant_Actual` de sus lotes.

## USUARIO

Quien entra al sistema. Don Santiago administra y Carlos cobra.

| Atributo | Para qué |
|---|---|
| `ID_Usuario` | Identifica a la persona que usa el sistema. |
| `Nombre`, `Apellido` | Salen en el turno y en el ticket. |
| `Username` | Nombre con el que inicia sesión. Es único. |
| `Email` | Contacto de esa cuenta. |
| `Password` | Clave de acceso. En el sistema se guarda cifrada. |
| `Estado` | Activo o inactivo. Un cajero que ya no trabaja no entra, y sus turnos viejos se conservan. |
| `Es_Admin` | Separa al administrador del cajero. El cajero cobra y abre caja. El administrador ve costos, reportes y configuración. |

## CATEGORIA

Agrupa el catálogo: lácteos, abarrotes, snacks, papelería y limpieza. En la venta, esos nombres forman la fila de tipos encima de la grilla. No hace falta otra tabla de categorías ni un campo de imagen.

| Atributo | Para qué |
|---|---|
| `ID_Categoria` | Identifica el grupo. |
| `Nombre` | Nombre con el que se busca y se filtra en el mostrador. |
| `Descripción` | Aclara qué productos entran en ese grupo. |

## PRODUCTO

El artículo del catálogo. Aquí no vive la cantidad de la góndola: esa está en el lote.

| Atributo | Para qué |
|---|---|
| `ID_Producto` | Identifica el artículo. |
| `ID_Categoria` | Indica a qué grupo pertenece. El catálogo de la venta se parte por este dato. |
| `ID_Usuario` | Indica quién lo dio de alta. |
| `Barcode` | Código único del artículo. En el mostrador sirve para buscarlo y para identificar la línea que se agrega al ticket. |
| `Nombre` | Lo que ve el cajero en la ficha. También se usa para buscar. |
| `Descripción` | Presentación u otra nota del artículo. |
| `Stock_Min` | Umbral de la alerta. Se compara con la suma de sus lotes. |
| `Precio_Costo` | Costo vigente. Sirve para el próximo lote. El costo viejo no se pisa aquí. |
| `Precio_Venta` | Precio de mostrador de hoy. |
| `Unidad` | Unidad, kilo o litro. Permite vender por peso. |
| `Estado` | Activo o inactivo. Un producto descontinuado no se borra, porque sus ventas quedan. |

## LOTE

Una partida física de un producto, con su vencimiento y su cantidad.

| Atributo | Para qué |
|---|---|
| `ID_Lote` | Identifica la partida. |
| `ID_Producto` | Indica de qué artículo es. |
| `Codigo_Lote` | Código de esa partida. No se repite dentro del mismo producto. |
| `Fecha_Vencimiento` | Fecha de caducidad. Va vacía en lo que no vence. |
| `Costo_Unitario` | Costo al que entró esa partida. Puede ser distinto del costo vigente del producto. |
| `Cant_Inicial` | Cantidad con la que llegó. |
| `Cant_Actual` | Lo que queda. Baja con cada venta registrada. |

## PERSONA

Directorio de proveedores. No es quien inicia sesión, y la venta no pide un cliente.

| Atributo | Para qué |
|---|---|
| `ID_Persona` | Identifica a la persona o a la empresa. |
| `Nombre`, `Apellido` | Datos de una persona. |
| `Empresa` | Nombre del negocio. |
| `Dirección`, `Teléfono` | Cómo ubicarlo. |
| `Descripción` | Qué mercadería trae. |
| `Tipo_Persona` | Queda en proveedor. La pantalla no registra clientes. |
| `Estado` | Activo o inactivo. Un proveedor inactivo no puede recibir compras nuevas. |
| `Fecha_Registro` | Cuándo se anotó en el directorio. |

## COMPRA

Una entrada de mercadería. El stock entra y el costo del producto se actualiza. Si se pagó con la gaveta, el total también queda como gasto de ese turno.

| Atributo | Para qué |
|---|---|
| `ID_Compra` | Identifica la operación. |
| `ID_Persona` | El proveedor. Tiene que ser de tipo proveedor y estar activo. |
| `ID_Usuario` | Quién la registró. |
| `ID_Caja` | Turno del que salió el efectivo. Va vacío si no se pagó con la gaveta. |
| `Fecha` | Cuándo se anotó. |
| `Total` | Suma de las líneas. |

## DETALLE_COMPRA

Cada producto de esa compra. Al guardarla se crea un lote nuevo y el costo del producto pasa a ser el de esta línea.

| Atributo | Para qué |
|---|---|
| `ID_Detalle_Compra` | Identifica la línea. |
| `ID_Compra` | La compra a la que pertenece. |
| `ID_Producto` | Qué se compró. |
| `ID_Lote` | El lote que se creó con esa cantidad. |
| `Cantidad` | Cuánto entró. |
| `Costo_Unitario` | A cuánto se pagó cada unidad. |
| `Subtotal` | Cantidad por costo. |

## CAJA

Un turno. Se abre con una base y se cierra contando el efectivo.

| Atributo | Para qué |
|---|---|
| `ID_Caja` | Identifica el turno. |
| `ID_Usuario` | Indica quién lo abrió. |
| `Cash_In` | Monto base que había en la gaveta al empezar. |
| `Monto_Contado` | Efectivo contado al cerrar. Va vacío mientras el turno sigue abierto. |
| `Diferencia` | `Monto_Contado` menos lo que debía haber: base + ventas registradas − gastos. Va vacía con la caja abierta. |
| `Estado` | Abierta o cerrada. |
| `Fecha_Apertura` | Cuándo empezó el turno. |
| `Fecha_Cierre` | Cuándo terminó. Va vacía si sigue abierto. |

## GASTO

Dinero que sale de la gaveta durante el turno, con un motivo.

| Atributo | Para qué |
|---|---|
| `ID_Gasto` | Identifica la salida. |
| `ID_Caja` | Indica de qué turno salió el dinero. El usuario es el que abrió esa caja. |
| `ID_Compra` | Si el gasto nació de una compra pagada con la gaveta, apunta a esa compra. Va vacío en un gasto suelto, como bolsas o un flete. |
| `Descripción` | Motivo: pan, bolsa, pago menor, o la compra que lo generó. |
| `Monto` | Cuánto salió. |
| `Fecha` | Cuándo se anotó. |

## VENTA

La cabecera del ticket. Todo el cobro es en efectivo.

| Atributo | Para qué |
|---|---|
| `ID_Venta` | Identifica el ticket. |
| `ID_Caja` | Indica en qué turno se cobró. |
| `ID_Persona` | Queda vacío. La venta no registra cliente. |
| `Total` | Lo que debe pagar. Es la suma de los subtotales menos el descuento. |
| `Monto_Recibido` | Dinero que entregó el cliente. El vuelto es `Monto_Recibido` − `Total`. |
| `Descuento` | Rebaja del ticket completo. Puede ser cero. |
| `Fecha` | Cuándo se cobró. |
| `Estado` | Registrada o anulada. La anulada no suma a la caja ni descuenta stock. |

## DETALLE_VENTA

Cada línea del ticket. Una venta tiene varias líneas.

| Atributo | Para qué |
|---|---|
| `ID_Detalle` | Identifica la línea. |
| `ID_Venta` | Indica a qué ticket pertenece. |
| `ID_Lote` | Indica qué partida se descontó. El producto se conoce por ese lote. |
| `Cantidad` | Unidades o peso vendidos. Es decimal. |
| `Precio_Historico` | Precio de venta de ese momento. No cambia si mañana sube el producto. |
| `Costo_Historico` | Costo de ese momento. Sirve para calcular la ganancia de esa línea. |
| `Subtotal` | `Cantidad` × `Precio_Historico`. Queda guardado como salió en el ticket. |

## CONFIGURACION

Datos fijos del local, uno por fila.

| Atributo | Para qué |
|---|---|
| `ID_Configuracion` | Identifica el parámetro. |
| `Clave` | Nombre del dato: nombre del local, dirección, teléfono, mensaje del ticket. |
| `Valor` | El dato que se imprime o se muestra. |
