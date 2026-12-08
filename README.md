# Vivi completo · Presentación y juego con sala, código y QR

## Lo que hace
- El presentador crea una sala y obtiene un código de 6 dígitos.
- Cada participante abre la misma dirección desde su celular, escribe el código y un apodo.
- El anfitrión ve quién entró y pulsa **Empezar partida**.
- 20 preguntas, cuatro botones de colores, cuenta regresiva y una respuesta por persona.
- Resultados, votos por opción, explicación y clasificación entre participantes.
- El anfitrión avanza las preguntas o termina la partida.
- Hasta 50 participantes por sala. Las salas caducan a las 3 horas.

## Importante: todavía no está publicado
Este paquete contiene la aplicación lista para desplegar, no una sala ya alojada ni un enlace público. Abrir los HTML sueltos no ejecuta el juego. Necesita un servidor web. Ningún participante instala nada una vez publicado.

## Publicarlo desde el navegador en Render
1. Crea un repositorio en GitHub y sube **el contenido de esta carpeta** (app.py, requirements.txt, render.yaml, questions.json, templates y static). No subas bases de datos ni sesiones de prueba.
2. En Render, selecciona **New → Blueprint**, conecta GitHub y elige ese repositorio. Render detectará render.yaml.
3. Revisa el servicio y confirma el despliegue. El proveedor puede pedir cuenta o facturación; sus planes y disponibilidad pueden cambiar.
4. Al terminar, Render mostrará una dirección HTTPS pública. Esa es la dirección que compartes con los jugadores.
5. Entra desde tu computadora, crea una sala y comparte el código. Los jugadores entran por la página de inicio, **no por la URL del anfitrión**.

El archivo de despliegue crea una clave de sesión y activa cookies seguras para HTTPS. No cambies de pestaña privada ni borres cookies durante la partida: identifican al anfitrión y a cada jugador.

## Cómo presentar
Proyecta la pantalla del anfitrión en pantalla completa. Cada persona juega desde su celular. Espera a que todos aparezcan en la sala y luego inicia. El anfitrión puede cerrar una pregunta antes del tiempo y revelar los resultados. Solo se permiten entradas antes de comenzar.

## Puntuación
Respuesta incorrecta o sin responder: 0. Respuesta correcta: entre 500 y 1000 puntos según el tiempo restante al recibirla en el servidor. Solo cuenta la primera respuesta. La clasificación muestra los empates por orden de entrada, no como victoria por desempate académico. Puedes elegir 15, 30, 45 o 60 segundos por pregunta.

## Actualización y límites
La actualización entre dispositivos es automática, aproximadamente cada 2 segundos. No utiliza Google Forms ni Kahoot. Es un diseño original inspirado en concursos de preguntas.
Esta edición usa un servidor y SQLite: es adecuada para una clase o demostración pequeña, no para eventos masivos. No se ha realizado una prueba de carga de 50 dispositivos. El alojamiento gratuito puede entrar en reposo; ábrelo antes de la clase. Si se reinicia el servicio o se despliega una nueva versión, pueden perderse las salas y puntuaciones. No se sincroniza con la presentación anterior; puedes usar ambos en pestañas distintas.

## Privacidad y seguridad
No se pide correo, cuenta ni nombre real. Usa apodos. Los datos temporales incluyen apodo, respuestas y puntuación. La limpieza elimina las salas caducadas cuando se crea una nueva; el operador puede borrar la base de datos para retirarlas antes. No hay analítica ni scripts de terceros.
Se incluyen validación de formularios, escape de texto, protección CSRF, autorización separada del anfitrión, cookies firmadas y rechazo de respuestas duplicadas o fuera de tiempo. Para centros con requisitos de privacidad, revisa el proveedor y sus registros antes de publicar. Esta es una aplicación educativa, no un examen supervisado ni un sistema antitrampas.

## Cambiar las preguntas
Edita questions.json: text es la pregunta, options contiene cuatro respuestas, correct es el índice de la correcta (0 a 3), explanation es la explicación. Las metas y cifras del caso de tienda son ilustrativas. Fuentes del material: Pressman (2010), Sommerville (2011), ISTQB CTFL v4.0 (2023).


## QR automático y presentación integrada
Esta versión incluye la presentación animada original de 20 pantallas, sin robot ni sonido, y el juego multijugador dentro del mismo sitio.
- Desde el inicio, abre **Abrir presentación animada** para exponer.
- Para jugar, crea una sala. Se muestran el código numérico y un QR real generado para la dirección del sitio.
- Los participantes escanean el QR y escriben su apodo. La sala se rellena automáticamente.
- El anfitrión pulsa **Empezar partida** cuando todos hayan entrado.
- Puedes descargar el QR desde la sala para proyectarlo o imprimirlo. No compartas la dirección privada del anfitrión.
- El QR solo funciona para otros dispositivos cuando el sitio ya está publicado. Un QR de una ejecución local no es un enlace público.
- No se incluye un QR estático con un enlace inventado: el servidor lo crea con su dirección real al abrir cada sala.

## Ruta de exposición
La presentación está en /presentacion/ dentro del sitio. Su contenido e imágenes originales están en la carpeta presentation. Conserva la información de las 20 diapositivas, ejemplos, tabla de severidad, métricas y referencias. No contiene audio. La etiqueta solicitada se eliminó de la portada.
