# Créditos

El asistente de voz accesible es software libre, bajo la licencia GPL 2 o posterior
(ver COPYING). Copyright (C) 2026 Punky y colaboradores.

Usa o se inspira en estos proyectos libres. Gracias a sus autores.

- **NVDA (NonVisual Desktop Access).** De NV Access Limited y colaboradores. GPL 2 o posterior.
  https://www.nvaccess.org — https://github.com/nvaccess/nvda
  - Usamos nvdaControllerClient (LGPL 2.1) para hablar por NVDA.
  - Tomamos como referencia sus comandos, su configuración y su inicio automático.
- **Orca.** Proyecto GNOME; copyright de Sun Microsystems, Igalia S.L. y colaboradores. LGPL 2.1 o posterior.
  https://orca.gnome.org — https://gitlab.gnome.org/GNOME/orca
  - Tomamos como referencia sus comandos, su control remoto por D-Bus y sus extensiones.
- **Vosk y el modelo pequeño en español (vosk-model-small-es-0.42).** De Alpha Cephei y AC Technologies LLC. Apache 2.0.
  https://alphacephei.com/vosk
  - Incluye Kaldi y OpenFST, ambos Apache 2.0.
- **PortAudio.** De Ross Bencina, Phil Burk y colaboradores. MIT.
- **sounddevice.** De Matthias Geier. MIT.
- **wxPython y wxWidgets.** De Robin Dunn y el equipo de wxPython; wxWidgets de Julian Smart y su equipo. wxWindows Library Licence.
- **pywin32.** De Mark Hammond y colaboradores. PSF y licencias tipo BSD.
- **Python.** De la Python Software Foundation. PSF.
- **Bibliotecas de ejecución de GCC** (dentro de Vosk). De la Free Software Foundation. GPL 3 con la excepción de biblioteca de ejecución de GCC.
- **requests, urllib3, idna, charset-normalizer, certifi, tqdm, srt, websockets, cffi, pycparser, colorama y numpy.** De sus respectivos autores. Licencias MIT, BSD, Apache 2.0 y MPL 2.0; ver la carpeta licencias.

## Sonidos

- **Chasquidos de dedos provisorios** (sonidos/chasquidos). Generados por el proyecto con Python. GPL 2 o posterior. Se reemplazarán por grabaciones de Punky; su licencia y crédito se anotarán aquí.
- **Pitidos suaves y claros.** Generados por el proyecto con fórmulas matemáticas. GPL 2 o posterior.

## Voces

El asistente no incluye voces: habla por el lector de pantalla (NVDA u Orca) o por las voces ya instaladas en el sistema, como SAPI 5, Windows OneCore o speech-dispatcher con eSpeak NG. Las voces de propietario solo se usan si la persona las tiene instaladas con su propia licencia. Si más adelante se incluye Piper, aquí se anotarán Piper y cada voz incluida, solo con licencias libres.
