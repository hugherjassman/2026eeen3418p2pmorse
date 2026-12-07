This Project was built using Micro Python
Drivers were pulled from GitHub under copyright from Ross Hughes and is licensed under the MIT License
For issues or questions contact shitass.pickle@gmail.com (real email excuse unprofessionalism)

As someone with an interest in morse code, finding others who share that value has been limited. Inspired by language learning applications, this pair of devices was created to host a system to teach morse code by providing an environment to text for practice as well as a memory game (using the mpu6050 for tilt controls using I2C) and a pairing system for wireless communication for experience in communicating with others using it. A 5 state FSM was used to transition between options in a GUI based on a list modified by the joystick.  Using an interrupt, when the button state changes it uses a 20ms debouncing delay and allows for adjustment using the init state. That interrupt also allows for a long hold check to return to the menu state at any time. This system also allows for information to be saved to the flash by dumping save data (high score from game) and calling it in a check, updating when a higher value exists. Battery powered by 2500mAh battery recharged through a tp4056 allowing for a runtime of 11.3 hours.

	Build status still in early stages, demo warning still in effect, limited game implementation, lack of mpu6050 calibration, no adjustment of buzzer and unoptimized code due to severe time constraints. Notice incorrect name of state in menu, Idle should be renamed GAME. Connected and wired through a 5x7cm protoboard, each thru hole with pegs secured together using m2-m4 heat thread inserts and matching screws If missing these, consider using Using: https://a.aliexpress.com/_mKxN1uP , https://a.aliexpress.com/_mta2D5h  (not affiliated) As an alternative in testing melting around seams secured project well but disallows modifications without great efforts.
	When printing with PETG I recommend printing at around 235c and keep print bed around 75c, print v3inputtest sideways with supports to keep supports down and lower branch diameter to make cleanup easier. Also slow print speed by around 60%, turn off fans for first few layers then start them on low, keep nozzle insert in open air to prevent clogging. If printer has dual extruders, opt for supports of PLA or lower temp resistant filament for easier cleaning. While assembling and installing pins after thread inserts, careful of pins  as depending on print orientation they may be fragile, melting fracture will hold enough for installation. 

Included code should be: main.py, vga8x8.py, st7789.py, morselist.py
Included models should be: v3inputtst.stl, shellv3test.stl, batteryholdtest.stl, Part3.stl
Models were printed using PETG, careful with buzzer volume

credits:
[1]	Raspberry Pi Ltd., “RP2350 Datasheet.” [Online]. Available: https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf (accessed Nov. 5, 2026).
[2] Shilleh, Creating a Wireless Network With Raspberry Pi Pico W: AP Mode Walkthrough (Part 1), (July 14, 2023). Accessed: Nov 6, 2026. [Video]. Available: https://youtu.be/cZNoXXIEPbg 
[3] Crystalfontz America, Inc., “2.8’ 240X320 IPS TFT Display,” Crystalfontz America Inc., Mar. 06, 2024. https://www.crystalfontz.com/product/cfaf240320j0028tn-240x320-2-point-8-inch-ips-tft (accessed Dec. 06, 2026). 
[4]  M. Shahid, “ST7789 Display Pi Pico | Python Tutorial | 		SPI Communication,” Techatronic, June 11, 2021. https://		techatronic.com/st7789-display-pi-pico/ (accessed Dec. 		06, 2026). 
[5]   Bhavesh Kakwani, How to Configure Your MicroPython 		Project With JSON Files, (Sept. 18, 2023). Accessed: 		Nov. 18, 2026. [Video]. Available: https://			www.youtube.com/watch?v=xcVGfjlLReE
[6] “MPU6050 Power Consumption - Adafruit Industries,” 		Adafruit.com, Mar. 08, 2022. https://forums.adafruit.com/		viewtopic.php?t=189146 (accessed Nov 10, 2026).
[7]  Izzat Ullah. Syed, “In-Class Lab Handouts” [FALL-26] 		EEEN-3418-201 - MICROPROCESSORS AND 			MICROCONTR , TAMU-CC, Aug 24, 2026. [Online]. 		Available: https://canvas.tamucc.edu/courses/30454/		modules (Accessed: Aug. 24, 2026)
[8] AI usage under Deepseek for use in troubleshooting display in development, crash prevention methods, server socket debugging, etc.
