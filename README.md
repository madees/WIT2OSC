# WIT-motion sensor module to Open Sound Control

> **Statut du projet : abandonné**
>
> Le prototype WT901BLE/Nunchuck est abandonné pour les entrées D0-D3. Malgré le
> déverrouillage des registres, la configuration numérique des quatre ports, le
> polling des registres `0x41` à `0x44` et l'activation du flux continu par le
> registre `0x02`, aucune modification des ports n'a été remontée par le firmware
> Bluetooth du module. Les données d'accélération 3D et de température restent
> disponibles.
>
> Le matériel suivant est prévu pour remplacer le WT901BLE/Nunchuck :
> **Seeed Studio XIAO nRF52840 Sense**.
>
> Pour l'instant, le module matériel compatible conservé dans ce dépôt est le
> **WT9011DCL**.

### Purpose and specifications
Uses IMU sensors module from https://www.wit-motion.com/ahrs.html
and send the attitude datas by Open Sound Control (OSC) protocol (UDP over Ethernet).
Those sensors uses:
1. The module integrates high-precision gyroscopes, accelerometers, and geomagnetic field sensors, and uses high-performance microprocessors and advanced dynamics calculation and Kalman dynamic filtering algorithms to quickly solve the current real-time motion posture of the module.
2. The module integrates an attitude solver and cooperates with the dynamic Kalman filter algorithm to effectively reduce measurement noise and improve measurement accuracy. It can accurately output the current attitude of the module in a dynamic environment, with an attitude measurement accuracy of 0.2°, extremely high stability, and even better performance than some professional inclinometers.
3. The Z-axis heading angle is added to the geomagnetic sensor filter fusion, which solves the cumulative error caused by the drift of the gyroscope integral in the 6-axis algorithm, and can output heading angle data stably for a long time.
4. The output content can be selected arbitrarily, the data output frequency is 200Hz, and the default is 10HZ.
5. Reserve 4 expansion ports, which can be configured as analog input, digital input, digital output and other functions.
6. Using stamp hole gold plating technology, it can be embedded in the user's PCB board. The 4-layer PCB board technology is thinner, smaller and more reliable.
7. Bluetooth 5.0: supports Android/IOS operating system

### Sources
Files originated from Wit-motion Python SDK :
See https://github.com/WITMOTION/WitBluetooth_BWT901BLE5_0/tree/main/Python/BWT901BLE5.0_python_sdk

See in /assets for protocol documentaiton and module datasheet.

About OSC : https://opensoundcontrol.stanford.edu/index.html

Send 3D angles commands:
/WT/angX
/WT/angY
/WT/angZ

And board temp
/WT/temp

And Joystick positions and buttons :
/WT/joyX
/WT/joyY
/WT/joyC
/WT/joyZ

## Dependencies
### pyhtonosc
https://pypi.org/project/python-osc/
For OSC communication as UDP client.

### bleak
https://pypi.org/project/bleak/
For Bluetooth LE 5.0 coms.

### WT_Nunchuck.py
This describes the device class.

## WTNUNCHUCK Project

### État du projet
Le prototype WTNUNCHUCK est arrêté. Le firmware du WT901BLE n'a remonté de façon
fiable aucun état sur les entrées auxiliaires D0-D3, ni en interrogation des
registres ni en sortie continue. Ce dépôt reste disponible comme implémentation
historique et support de test du protocole, mais il ne constitue plus la cible
matérielle pour le développement futur.

La prochaine implémentation utilisera le Seeed Studio XIAO nRF52840 Sense,
avec communication Bluetooth Low Energy et contrôle direct des boutons et
potentiomètres du Nunchuck.

I first use a WITMOTION WT9011DCL :
https://witmotion-sensor.com/products/wt9011dcl-bluetooth5-0-compact-size-accelerometer-inclinometer-sensor
As a wireless battery powered plug and play solution for 3D pointing device.
![WT9011DCL](https://witmotion-sensor.com/cdn/shop/files/WT9011DCL.jpg)

I also used in as alternative project a refurbished Nitendo Nunchuck enclosure with its joystick and buttons.
I've added a battery, USC C charger, and WT901BLE sensor module.
So, it becomes a 3D pointer device with additionnal joystick and triggers.

![WTNUNCHUCK closed](/assets/images/IMG_3623.jpeg)
![WTNUNCHUCK open](/assets/images/IMG_3624.jpeg)
Joystick and buttons are connected to D0..D3 expansion ports.
### Usage
Run WIT2OSC-NUNCHUCK.py
By default, the script discovers a WT sensor interactively and uses the standard
WT9011DCL attitude model. The fixed MAC address can be selected with
`--mode mac --mac "A0:B1:C2:D3:E4:F5"`. The historical Nunchuck model remains available
with `--module nunchuck`.

It sends OSC to local (127.0.0.1) IP and port 50061 by default.

```powershell
python WIT2OSC-NUNCHUCK.py --mode scan --module standard --ip 127.0.0.1 --port 50061
python WIT2OSC-NUNCHUCK.py --mode mac --mac "A0:B1:C2:D3:E4:F5" --module standard
python WIT2OSC-NUNCHUCK.py --mode mac --mac "38:1E:C7:E4:EA:BB" --module nunchuck --debug
```

### Exemple of application
The .noisette file for https://benjamin.kuperberg.fr/chataigne/en
Gives an example to collect the OSC input and control Point2D object.
angZ (horizontal plane) give the position of object (azimuth), angX (elevation) the distance of the object.
angY (pitch) can be mapped to aux send (reverb).
