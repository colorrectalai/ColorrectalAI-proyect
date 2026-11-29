# Evaluación de usabilidad con usuarios · ColorrectalAI (CP-15, RF-010, RNF-014.1)

- **Fecha:** noviembre de 2026 (registrada el 28/11/2026)
- **Versión evaluada:** producción en Railway (https://colorrectalai-production.up.railway.app)
- **Método:** sesión individual de uso libre de la plataforma (crear cuenta, cargar una imagen de endoscopia y revisar el resultado) seguida de una entrevista abierta sobre la experiencia.
- **Moderación:** equipo System Force.
- **Participantes:** 5 personas con perfiles distintos, ninguna del equipo de desarrollo.

| N.º | Participante | Perfil |
| --- | --- | --- |
| 1 | Alexandra | Fisioterapeuta |
| 2 | Fredy | Docente, poco uso de páginas web |
| 3 | Lucía | Ama de casa |
| 4 | Felipe | Ingeniero de Sistemas |
| 5 | Stephany | Médica |

## Comentarios de los participantes

1. **Alexandra (fisioterapeuta):** la percibió intuitiva y fácil de manejar. Valoró que funcione dentro del marco legal para el uso de imágenes y que aclare que los resultados no constituyen un diagnóstico.
2. **Fredy (docente):** aunque no usa páginas web con frecuencia, entendió cómo usarla sin explicaciones detalladas. Propuso que los resultados no se presenten solo con números o gráficos, sino también con una explicación descriptiva.
3. **Lucía (ama de casa):** la encontró sencilla y práctica. La usaría si tuviera certificación o la implementara un hospital, porque reduciría la espera de los análisis iniciales.
4. **Felipe (ingeniero de sistemas):** el diseño es claro y directo. El análisis, el nivel de confianza y las regiones de interés están bien presentados, y la plataforma funciona de forma estable.
5. **Stephany (médica):** la propuesta podría ahorrar tiempo a los profesionales de la salud. Destacó la facilidad de uso y la claridad de los resultados.

## Análisis

| Aspecto | Hallazgo | Participantes |
| --- | --- | --- |
| Facilidad de uso | Se usa sin instrucciones previas, incluso por personas que casi no usan la web | 5 de 5 |
| Diseño y presentación | Interfaz clara; ROI, confianza y gráficos comprensibles | 4 de 5 |
| Utilidad percibida | Podría ahorrar tiempo en análisis iniciales | 3 de 5 |
| Confianza y aspectos legales | Se valora el aviso de que no es un diagnóstico y el uso legal de las imágenes | 3 de 5 |
| Oportunidad de mejora | Explicar el resultado con texto, además de números y gráficos | 1 de 5 |

## Resultado frente a los criterios

- **Tarea completada sin ayuda:** 5 de 5 participantes (100 %; meta de CP-15: 80 %).
- **Percepción general:** favorable en los cinco perfiles.
- **Cuestionario SUS:** se aplicó el 29/11/2026 (ver la sección siguiente); SUS medio **83,1** (meta de CP-15: 68).
- **Mejora propuesta:** agregar una explicación en lenguaje sencillo del resultado (clasificación, confianza y región).

## Cuestionario SUS (29/11/2026)

- **Instrumento:** System Usability Scale (10 afirmaciones, escala de 1 a 5) en Google Forms, aplicado después de usar la plataforma en Railway (`develop@7c4a2e7`).
- **Respuestas:** 9. Cada persona escribió su propio código; hay códigos repetidos (tres «P06») y dos sin el prefijo P («01», «02»), así que no se puede asegurar que sean 9 personas distintas. Se incluyen todas tal como llegaron.
- **Cálculo:** impares = respuesta − 1; pares = 5 − respuesta; suma × 2,5.

| Código | Tipo de usuario | Dispositivo | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | SUS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | Otro | Computador | 5 | 1 | 5 | 1 | 5 | 1 | 5 | 1 | 5 | 1 | 100,0 |
| 02 | Estudiante | Computador | 4 | 1 | 5 | 1 | 4 | 2 | 5 | 1 | 5 | 4 | 85,0 |
| P01 | Profesional | Computador | 4 | 1 | 3 | 2 | 4 | 1 | 4 | 1 | 5 | 2 | 82,5 |
| P06 | Estudiante | Computador | 5 | 1 | 5 | 5 | 5 | 1 | 5 | 1 | 1 | 1 | 80,0 |
| P02 | Estudiante | Celular | 5 | 1 | 1 | 2 | 5 | 1 | 4 | 5 | 5 | 2 | 72,5 |
| P03 | Otro | Celular | 3 | 3 | 2 | 3 | 5 | 1 | 4 | 3 | 5 | 2 | 67,5 |
| p06 | Estudiante | Computador | 5 | 1 | 5 | 1 | 4 | 1 | 4 | 1 | 4 | 1 | 92,5 |
| P06 | Estudiante | Celular | 4 | 2 | 4 | 1 | 5 | 1 | 5 | 1 | 4 | 1 | 90,0 |
| P04 | Estudiante | Computador | 4 | 1 | 4 | 1 | 5 | 2 | 4 | 5 | 4 | 1 | 77,5 |

| Indicador | Valor |
| --- | --- |
| SUS medio | **83,1** |
| Mediana | 82,5 |
| Desviación estándar | 10,1 |
| Mínimo y máximo | 67,5 y 100 |
| IC 95 % (t de Student, n = 9) | 75,3 a 90,8 |

- **Mejor valorado:** funciones bien integradas (P5, media 4,7) y pocas inconsistencias (P6, media 1,2).
- **Más bajo:** facilidad de uso (P3, media 3,8) y «muy difícil de usar» (P8, media 2,1). Las tres respuestas desde celular promedian 76,7 frente a 86,2 desde computador.
- **Respuestas contradictorias:** P02 marcó 1 en «fácil de usar» y 5 en «muy difícil de usar»; P04 y el primer P06 tienen pares parecidos. Es probable que hayan confundido el sentido de las afirmaciones negativas; no se corrigieron.
- **Comentarios:** «bastante dinámica» y «Bueno en términos generales».

**CP-15: aprobada.** SUS medio 83,1 ≥ 68 y 5 de 5 participantes completaron la tarea sin ayuda.

> Resultado académico y experimental. La plataforma no constituye un diagnóstico médico.
