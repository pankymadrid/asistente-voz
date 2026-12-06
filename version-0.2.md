# Especificación de la versión 0.2 del asistente

Definida por Punky el 6 de diciembre de 2026.

## Escuchar
- Para hablar: doble toque en Control derecho, manteniéndolo apretado en el segundo toque. Escucha mientras está apretado y deja de escuchar al soltarlo.
- Ventaja extra: en NVDA, apretar Control calla la voz, así el micrófono no escucha a NVDA.
- Un atajo de teclado para cerrar el asistente, además de decir "salir".

## Confirmación de cada orden
- Por defecto (opción C): sonido corto para las órdenes simples y frase corta para las importantes.
- En la configuración se puede cambiar a: solo sonido, solo frase, o sonido y frase.

## Dictado de textos
- Por defecto: antes de escribir, el asistente lee en voz alta lo que entendió y espera la confirmación.
- Un toque simple en Control derecho silencia esa lectura.

## Cuando no entiende una orden
- Mezcla de decir lo que escuchó y sugerir: "Escuché 'abre crom'. ¿Quisiste decir 'abre Chrome'?".
  - Confirmar: Control derecho + Enter.
  - Reintentar: doble toque en Control derecho manteniéndolo, y hablar de nuevo encima.
  - Cancelar por completo, sin reintentar: Control derecho + Escape.
- Si no hay ninguna orden parecida: "Escuché 'abre crom'. No conozco esa orden."
- Esta misma forma de confirmar (Control derecho + Enter) y cancelar (Control derecho + Escape) se usa también al confirmar un dictado.

## Dónde busca programas, carpetas y archivos
- Por defecto: programas del menú Inicio y carpetas personales (Documentos, Escritorio, Descargas, Música, etc.).
- En la configuración se pueden agregar carpetas extra.
- Permisos parecidos a los de Claude Code: el asistente solo actúa libremente en las carpetas permitidas; si una orden necesita otra carpeta, pregunta antes y se puede agregar a la lista de permitidas.

## Sin conexión a internet (para cuando lleguen las órdenes con internet)
- Dice "No hay conexión a internet".
- Guarda el pedido y lo hace solo cuando vuelve la conexión ("te digo el clima cuando vuelva").
- Solo a la tercera vez que se insiste con una orden que necesita internet, pregunta si quieres comprobar la conexión del equipo (Wi-Fi, cable o modo avión). Antes de eso no lo ofrece.

## Sonidos por defecto
- Chasquidos de dedos, muy cortos, generados por el proyecto o grabados y liberados (CC0 o licencia libre compatible), con crédito.
- Un chasquido: orden simple hecha / empieza a escuchar.
- Dos chasquidos: orden importante hecha o pide confirmación.
- Tres chasquidos: error, no entendió o canceló.
- Las combinaciones exactas se pueden cambiar en la configuración.

## Voz por defecto
- Por defecto habla por NVDA (en Linux, por Orca).
- Si NVDA no está instalado o no se puede usar, usa la voz por defecto de Windows (SAPI 5 / OneCore). En Linux, speech-dispatcher (en Debian normalmente con eSpeak NG), la misma que usa Orca.
- Configurable: se pueden instalar y elegir otras voces, tanto gratuitas como de propietario.
  - El asistente usa las voces que ya están instaladas en el sistema (por ejemplo voces SAPI 5 compradas aparte por el usuario). El proyecto no incluye ni vende voces de propietario; solo las usa si el usuario tiene su propia licencia y esa licencia permite usarlas en otros programas.
  - Opcional más adelante: Piper (voz neuronal libre, más pesada). El programa es GPL-3.0-or-later, compatible con nuestra GPL-2.0-or-later. Cada voz de Piper tiene su propia licencia y muchas, como la española "Sharvard", son solo de uso no comercial: incluir solo voces con licencia libre y anotarlas en CREDITOS.md.

## Ventana de configuración
Simple, en una sola ventana, hecha con wxPython (accesible con NVDA y Orca; no usar Tkinter). Opciones, en este orden:
1. Iniciar el asistente al encender el computador.
2. Elegir la tecla para hablar.
3. Elegir el micrófono.
4. Voz: hablar por NVDA o con voz propia. Pestaña o submenú de opciones avanzadas para elegir entre las voces instaladas en el sistema y ajustar la velocidad.
5. Sonidos de aviso (por defecto chasquidos de dedos, ver arriba): banco de sonidos libres, muy cortos y rápidos, que no interrumpan la detección de voz. Más adelante, opción de usar sonidos grabados por el proyecto.
6. Conectar una IA por internet (preparado para más adelante).
7. Editar órdenes y nombres propios para programas y carpetas.
8. Forma de confirmar las órdenes (ver arriba).

## Pendiente de la investigación
- Usar los mismos comandos de NVDA y Orca donde sea posible (ver informe-referencias.md).
- Licencia del proyecto y créditos (ver LICENCIAS.md).

## Pendiente para la próxima versión
- Colores de la ventana de configuración: poder elegir entre la paleta normal, una versión oscura con letras blancas y una versión de alto contraste. Por defecto, seguir la configuración de colores de Windows.
- Elegir micrófono con confirmación:
  - Visual: un punto al lado de cada micrófono que se ilumina o cambia de color cuando capta sonido.
  - Auditiva por defecto: al elegir un micrófono, hablar unos segundos y el asistente dice "Te escucho bien", "Te escucho muy bajo" o "No llega sonido de este micrófono".
  - Botón "Probar": escucharse a uno mismo por los audífonos durante unos segundos.
  - Opción avanzada: un tono suave que sube y baja con el volumen de la voz, como los pitidos de progreso de NVDA.
