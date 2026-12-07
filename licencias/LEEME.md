# Licencias de terceros

Esta carpeta guarda el texto de las licencias de las piezas que usa el asistente.
La licencia del asistente mismo está en el archivo COPYING: GPL 2 o posterior.
El resumen y la explicación están en LICENCIAS.md. Esto no es asesoría legal.

| Archivo | Pieza |
|---|---|
| GPL-3.0.txt | Términos bajo los que se usa el programa completo junto con Vosk (Apache 2.0) |
| Apache-2.0.txt | Vosk, el modelo vosk-model-small-es-0.42, Kaldi y OpenFST (dentro de libvosk.dll) y requests |
| requests-NOTICE.txt | Aviso NOTICE de requests, que pide Apache 2.0 |
| GCC-excepcion-biblioteca-3.1.txt | Excepción de biblioteca de ejecución de GCC, para libgcc_s_seh-1.dll y libstdc++-6.dll, que vienen dentro de Vosk. Están bajo GPL 3 con esta excepción |
| LGPL-2.1.txt | Texto general de la LGPL 2.1, la licencia de Orca, por si se reutiliza su código |
| nvdaControllerClient-LGPL-2.1.txt | nvdaControllerClient.dll, de NV Access, en el programa y dentro del instalador (para que el instalador hable por NVDA). Su código fuente está en github.com/nvaccess/nvda |
| NVDA-licencia-GPL-2-o-posterior.txt | NVDA 2026.3.2, de NV Access. Su instalador oficial va sin cambios dentro del instalador de Windows, para ofrecerlo si no hay lector de pantalla. GPL 2 o posterior, con dos excepciones. Código fuente: github.com/nvaccess/nvda, etiqueta release-2026.3.2 |
| wxPython-wxWindows-Library-Licence.txt | wxPython y wxWidgets |
| Python-PSF.txt | Python 3.12 |
| pywin32-win32.txt, pywin32-com.txt, pywin32-pythonwin.txt | pywin32. El paquete declara licencia PSF y sus archivos License.txt son de tipo BSD |
| PortAudio-MIT.txt | PortAudio, dentro de sounddevice |
| sounddevice-MIT.txt | sounddevice |
| cffi-MIT-0.txt | cffi |
| pycparser-BSD-3.txt | pycparser |
| urllib3-MIT.txt | urllib3 |
| idna-BSD-3.txt | idna |
| charset-normalizer-MIT.txt | charset-normalizer |
| certifi-MPL-2.0.txt | certifi |
| tqdm-MPL-2.0-y-MIT.txt | tqdm |
| srt-MIT.txt | srt |
| websockets-BSD-3.txt | websockets |
| colorama-BSD.txt | colorama |
| PyInstaller-GPL-2.0-con-excepcion.txt | PyInstaller: su "bootloader" va dentro de AsistenteVoz.exe. GPL 2 o posterior con excepción que permite distribuirlo con cualquier programa |
| InnoSetup-licencia.txt | Inno Setup, con el que está hecho el instalador para Windows |
| numpy-BSD-3-y-otras.txt | numpy (lo instala wxPython). BSD-3-Clause, 0BSD, MIT, Zlib y CC0; incluye las licencias de las bibliotecas que trae dentro |

Código fuente de NVDA: el instalador de Windows lleva NVDA 2026.3.2 sin cambios. Su
código fuente completo está en https://github.com/nvaccess/nvda (etiqueta
release-2026.3.2). Si lo pides, el proyecto te entrega una copia.

Importante al empaquetar: no incluir los archivos `*-asio.dll` de sounddevice
(`_sounddevice_data/portaudio-binaries`). Tienen el SDK ASIO de Steinberg, con
otra licencia, y el asistente no los necesita.
