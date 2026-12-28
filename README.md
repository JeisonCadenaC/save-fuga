<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/horizontal-oscuro.svg">
    <img src="marca/horizontal-claro.svg" alt="Save Fuga" width="420">
  </picture>
</p>

<p align="center">La forma más directa de pasar tus partidas de GTA VI entre <b>Vodka</b> y tu <b>PS5 con jailbreak</b>, en los dos sentidos.</p>

<p align="center">
  <a href="https://github.com/JeisonCadenaC/save-fuga/releases/latest"><b>Descargar para Windows</b></a> ·
  <a href="#cómo-se-usa">Cómo se usa</a> ·
  <a href="#créditos">Créditos</a> ·
  <a href="README.en.md">English</a>
</p>

![La ventana de Save Fuga con las partidas del PC a la izquierda y las de la PS5 a la derecha](docs/ventana.png)

Abres la app, haces el jailbreak y aceptas. No hay que escribir la IP de la consola, ni abrir nada en ella, ni descifrar archivos a mano.

## Qué hace

- **Encuentra tu PS5 en la red** y la reconoce aunque cambie de IP.
- **Espera el jailbreak** y carga ella sola en la consola el módulo que lee las partidas.
- **Pasa de cualquier ranura a cualquier otra.** Tu ranura 2 del PC puede ir a la 3 de la PS5, y la app recuerda la pareja.
- **Te dice qué lado va por delante** y propone qué copiar y dónde.
- **Guarda una copia antes de reemplazar nada**, relee lo escrito y comprueba que es idéntico. Las copias se restauran con un botón, también en la PS5.
- **Se niega a escribir con el juego abierto**, en el PC o en la PS5, y avisa si vas a perder progreso.
- **Tiene candados** para las ranuras que no quieres que se toquen.
- **Envía otros `.elf`** a la consola, por ejemplo para actualizar tu autoloader.
- Está en **español e inglés**.

### ¿Usas otro emulador, una Xbox o una PS5 sin jailbreak?

Entonces te conviene [GTA 6 Save to Anything](https://github.com/Noamb15/gta6-save-to-anything), de Noamb15: funciona con muchos más sistemas y también en Linux. Save Fuga solo hace un camino, el de Vodka y una PS5 con jailbreak, y procura que sea lo más corto posible.

## Cómo se usa

1. Descarga el `.zip` de la [última versión](https://github.com/JeisonCadenaC/save-fuga/releases/latest) y descomprímelo entero.
2. Abre `Save Fuga.exe`. No hay que instalar nada.
3. La primera vez, pulsa **Descargar** para bajar las dos piezas que faltan (abajo se explica cuáles).
4. Haz el jailbreak en la PS5 y elige tu consola cuando aparezca.
5. Cierra GTA VI en los dos lados, revisa lo que propone y acepta.

En la PS5 solo se puede escribir en ranuras que ya existan: si quieres usar una nueva, guarda antes una vez en ella desde el juego.

Windows puede avisar de que el programa es de un editor desconocido, porque no está firmado. Si pregunta por el cortafuegos, permite las redes privadas: hace falta para encontrar la consola.

## Qué descarga y de dónde

Estas piezas no son de Save Fuga y no van incluidas. La app las baja de una versión fija y **solo las usa si su SHA-256 coincide**.

| Pieza | Para qué | Origen |
|---|---|---|
| Claves de guardado | GTA VI cifra sus partidas. Se leen cuatro valores del archivo, que no se ejecuta. | [alfizari/GTA-6-Save-decrypt](https://github.com/alfizari/GTA-6-Save-decrypt) |
| Módulo para la PS5 | Lee y escribe las partidas en la consola. | [chewlord76/save-garage-jb-ps5](https://github.com/chewlord76/save-garage-jb-ps5) v1.68.6 |

Aparte de eso, la app solo habla con tu PS5. No envía tus partidas ni ningún dato a internet.

## Estado

Probado en Windows 11 con Vodka Continued 1.1.3 y una PS5 Pro con firmware 14.42.

- **PS5 → PC:** probado con la consola de verdad.
- **PC → PS5:** la ranura normal se ha probado en la consola con el mismo motor. La escritura desde la ventana, incluido el autoguardado, solo se ha probado con una consola simulada.
- En la lista del juego, la partida recién pasada puede salir con el nombre y la hora viejos hasta que el juego vuelva a guardar.

Guarda una copia de lo que no quieras perder. Si algo falla, abre un [issue](https://github.com/JeisonCadenaC/save-fuga/issues) y quita antes del registro lo que no quieras publicar.

## Aviso

Save Fuga no tiene relación con Rockstar Games, Take-Two Interactive, Sony Interactive Entertainment ni Microsoft, y ninguna de ellas lo aprueba. Grand Theft Auto, PlayStation y Xbox son marcas de sus dueños.

No incluye el juego, ni partes de él, ni ningún jailbreak. Está pensado para mover tus propias partidas del modo historia. Modificar una consola puede ir contra sus condiciones de uso y dejarte sin garantía o sin acceso a sus servicios. Lo usas bajo tu responsabilidad, sin ninguna garantía.

## Desde el código

Hace falta Windows y Python 3.13 o posterior.

```powershell
pip install -r requirements.txt
python programa/app.py
```

- `python empaquetar.py` crea el `.zip` portátil en `dist`.
- `python programa/pruebas/idiomas.py` comprueba que no falte ninguna traducción.
- `python programa/pruebas/prueba.py <carpeta temporal> <copias de una PS5>` prueba el resto con una PS5 simulada y una copia de tus partidas de Vodka, nunca con las originales.

Los textos en inglés están en `programa/textos.py`.

## Créditos

Hecho por **[JeisonCadenaC](https://github.com/JeisonCadenaC)**.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

Save Fuga es una versión modificada de Save Garage y no la oficial: NotHGM no la hace, revisa ni mantiene. Usa además el puente con la PS5 de [chewlord76](https://github.com/chewlord76/save-garage-jb-ps5) y el trabajo de [Noamb15](https://github.com/Noamb15/gta6-save-to-anything) con el formato de las partidas. La lista completa está en [CREDITOS.md](CREDITOS.md).

Licencia [GPL v3](LICENSE) con los términos adicionales de [NOTICE](NOTICE).

La marca une dos runas en una misma asta: **Sowilo**, la S, y **Fehu**, la F, «la riqueza que se mueve».
