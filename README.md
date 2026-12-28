<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/horizontal-oscuro.svg">
    <img src="marca/horizontal-claro.svg" alt="Save Fuga" width="420">
  </picture>
</p>

<p align="center">Pasa tus partidas de GTA VI entre <b>Vodka (PC)</b> y una <b>PS5 con jailbreak</b>, en los dos sentidos.</p>

<p align="center">
  <a href="https://github.com/JeisonCadenaC/save-fuga/releases/latest"><b>Descargar para Windows</b></a> ·
  <a href="#cómo-se-usa">Cómo se usa</a> ·
  <a href="#créditos">Créditos</a> ·
  <a href="#english">English</a>
</p>

![La ventana de Save Fuga con las partidas del PC a la izquierda y las de la PS5 a la derecha](docs/ventana.png)

## Qué hace

- **Encuentra tu PS5 en la red** y la reconoce aunque cambie de IP.
- **Espera el jailbreak** y carga en la consola el módulo que lee las partidas.
- **Encuentra las partidas de Vodka** y te deja elegir otra carpeta, otra ranura o un archivo suelto.
- **Te dice qué lado va por delante** y propone qué copiar y dónde.
- **Guarda una copia antes de reemplazar nada**, relee lo escrito y comprueba que es idéntico. Las copias se restauran con un botón.
- **Se niega a escribir con el juego abierto**, en el PC o en la PS5, y avisa si vas a perder progreso.
- **Tiene candados** para las ranuras que no quieres que se toquen.
- **Envía otros `.elf`** a la consola, por ejemplo para actualizar tu autoloader.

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

`python empaquetar.py` crea el `.zip` portátil en `dist`. Las pruebas usan una PS5 simulada y una copia de tus partidas de Vodka, nunca las originales: `python programa/pruebas/prueba.py <carpeta temporal> <copias de una PS5>`.

## Créditos

Hecho por **[JeisonCadenaC](https://github.com/JeisonCadenaC)**.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

Save Fuga es una versión modificada de Save Garage y no la oficial: NotHGM no la hace, revisa ni mantiene. Usa además el puente con la PS5 de [chewlord76](https://github.com/chewlord76/save-garage-jb-ps5). La lista completa está en [CREDITOS.md](CREDITOS.md).

Licencia [GPL v3](LICENSE) con los términos adicionales de [NOTICE](NOTICE).

La marca une dos runas en una misma asta: **Sowilo**, la S, y **Fehu**, la F, «la riqueza que se mueve».

## English

Save Fuga moves your GTA VI story saves between **Vodka (PC)** and a **jailbroken PS5**, both ways. It finds the console, waits for the jailbreak, loads the save module, backs up whatever it replaces and reads everything back to check it. The interface is in Spanish.

[Download the latest release](https://github.com/JeisonCadenaC/save-fuga/releases/latest), unzip it and open `Save Fuga.exe`. On first run it downloads the save keys and the PS5 module from their original projects and only uses them if their SHA-256 matches.

Not affiliated with or endorsed by Rockstar Games, Take-Two, Sony or Microsoft. It contains no game files and no jailbreak. No warranty: keep backups. GPL v3, based on Save Garage by NotHGM; this is a modified version, not the official one.
