# Arquitectura del asistente (versión 0.1)

El asistente trabaja en un ciclo de cuatro partes: escuchar, entender, actuar y hablar.
Hoy todo está en un solo archivo, asistente.py, separado en esas cuatro secciones.
Más adelante cada parte será un archivo propio, para cambiar una sin tocar las demás.

## 1. Escuchar (clase Oido)

- Usa Vosk con el modelo pequeño en español, que está en la carpeta modelos. Funciona sin internet.
- Al apretar Enter suena un pitido agudo y empieza a grabar del micrófono.
- Vosk se da cuenta solo cuando la persona deja de hablar. Entonces suena un pitido grave y entrega el texto.
- Si nadie habla, deja de escuchar a los 15 segundos.
- En el futuro: palabra de activación (por ejemplo "oye asistente") para no tener que apretar Enter.

## 2. Entender (función entender)

- Pasa el texto a minúsculas y le quita las tildes y los signos.
- Busca palabras clave de cada orden. Por ejemplo, "abre" y "notas" es la orden de abrir el bloc de notas.
- Acepta algunas palabras que Vosk suele escribir mal, como "crom" en vez de "Chrome".
- Si no encuentra una orden conocida, solo repite lo que oyó.

## 3. Actuar (función actuar)

- Ejecuta la orden: abrir programas, decir la hora o salir.
- Antes de abrir Chrome o Brave revisa que estén instalados.

## 4. Hablar (clase Voz)

- Si NVDA está abierto, el asistente habla por NVDA. Así usa la misma voz, velocidad y configuración que la persona ya tiene.
- Para eso usa el archivo lib\nvdaControllerClient.dll, el cliente oficial de NVDA, que tiene licencia libre LGPL.
- Si NVDA no está abierto, usa la voz de Windows (SAPI) y elige una voz en español si hay alguna.
- En Linux usará speech-dispatcher, el mismo sistema que usa Orca.
- Lo que el asistente oye y dice no se escribe en la pantalla, para que NVDA no lo lea dos veces. Queda guardado en asistente.log.

## Cómo se conectarán las IA más adelante

Se agregará una quinta parte, el "cerebro", entre entender y actuar.

1. Si la orden es básica (abrir un programa, la hora, el volumen), se resuelve en el equipo, sin internet. Es lo que hace hoy la versión 0.1.
2. Si es una pregunta o una tarea compleja, se envía a una IA. Puede ser Claude, OpenAI, Gemini o un modelo local. Habrá un archivo de configuración para elegir cuál usar y guardar las claves.
3. Cada IA se conecta con un "adaptador" pequeño: todos reciben un texto y devuelven una respuesta. Así se puede cambiar de IA sin tocar el resto del programa.
4. Niveles de permiso según lo que pida la orden:
   - Nivel 1, solo responder: la IA contesta una pregunta y el asistente lo dice. No toca nada del equipo.
   - Nivel 2, acciones seguras: abrir programas o buscar en internet. Se hacen sin preguntar.
   - Nivel 3, acciones que cambian cosas: crear o mover archivos, escribir textos, enviar mensajes. El asistente pregunta "¿Lo hago?" y espera un "sí".
   - Nivel 4, acciones delicadas: borrar, instalar, cambiar ajustes o pagar. Pide una confirmación más fuerte, o no se permiten.
5. La IA nunca ejecuta nada por su cuenta. Solo propone una acción, y el asistente revisa su nivel antes de hacerla.

## Archivos

- asistente.py: el programa.
- iniciar-asistente.bat: lo abre con doble clic.
- modelos\: el modelo de voz de Vosk (no se guarda en git porque es grande).
- lib\nvdaControllerClient.dll: el puente para hablar por NVDA.
- requisitos.md, equipo.md, arquitectura.md: documentación.
