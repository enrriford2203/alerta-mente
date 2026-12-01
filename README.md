# ALERTA-MENTE — edición pública gratuita

Esta carpeta contiene una versión **estática** preparada para publicarse gratuitamente en GitHub Pages.

## Qué incluye

- Interfaz adaptable a computadora, tableta y celular.
- Clasificadores de Regresión Logística y Naive Bayes exportados desde el conjunto de ejemplos del proyecto.
- Indicadores lingüísticos, procesamiento de texto, panel técnico, estadísticas e historial.
- El análisis se ejecuta dentro del navegador. El texto no se envía a un servidor ni se almacena en el historial.
- El historial y las estadísticas guardan solo metadatos y quedan en el almacenamiento local del navegador de cada persona.

## Diferencias frente a la edición privada Flask

- No requiere servidor Python, base de datos, contraseña ni servicio de pago.
- No hay una cuenta administradora ni un historial compartido: cada navegador conserva sus propios metadatos.
- Los datos locales pueden borrarse desde la aplicación o desde la configuración del navegador.
- Los archivos y el código de esta edición serán públicos al usar un repositorio público.
- No debe utilizarse para recopilar información emocional de otras personas ni para tomar decisiones sobre ellas.

## Publicar gratis con GitHub Pages

1. Una persona adulta responsable debe revisar el aviso de privacidad, el uso previsto y los archivos antes de publicar.
2. Inicia sesión en GitHub y crea un repositorio nuevo con visibilidad **Public**. GitHub Pages necesita un repositorio público para el flujo gratuito habitual.
3. Sube **todo el contenido de esta carpeta** a la raíz del repositorio. Deben quedar `index.html`, `app.js`, `styles.css`, `assets/config.json` y `.nojekyll` en las ubicaciones indicadas.
4. En el repositorio, abre **Settings → Pages**.
5. En **Build and deployment**, elige **Deploy from a branch**.
6. Selecciona la rama `main` y la carpeta `/(root)`, y guarda.
7. Espera a que termine la publicación. GitHub mostrará la dirección pública en la sección Pages, normalmente con formato `https://USUARIO.github.io/NOMBRE-REPOSITORIO/`.
8. Abre la dirección en una ventana privada y comprueba análisis, estadísticas, historial y borrado.

La publicación no se ha creado desde aquí: requiere que el titular autorice el acceso a su cuenta GitHub y cree o seleccione el repositorio.

## Comprobación local

Puedes abrir `index.html` con un servidor local sencillo, por ejemplo:

```bash
python -m http.server 8000
```

Después abre `http://localhost:8000`.

## Aviso importante

ALERTA-MENTE es un prototipo educativo de análisis de patrones lingüísticos. No es un servicio clínico, no diagnostica y puede equivocarse. No ingreses nombres, datos de contacto, información identificable ni contenido sensible. Si alguien necesita ayuda, debe acudir a una persona adulta de confianza y a profesionales adecuados. En México: Línea de la Vida 800 911 2000; emergencias 911.
