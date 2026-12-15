
##############################################################
#### Jamaleds - Logitech Wheel LEDs from LFS OutGauge ########
##############################################################

# SETUP: Wheel
LOGITECH_VID  = 0x046D
WHEEL_PID     = 0xC24F  # G29 (PC / PS3 mode)
#WHEEL_PID     = 0xC262  # G920
#WHEEL_PID     = 0xC26E  # G923 (XBOX / PC)
#WHEEL_PID     = 0xC266  # G923 (PS / PC)

# SETUP: OutGauge (Edit LFS's cfg.txt with LFS closed)
OUTGAUGE_HOST   = '127.0.0.1'
OUTGAUGE_PORT   = 49999
OUTGAUGE_HAS_ID = True   # ID zero = False, any other ID = True

# SETUP: minimum revs per level, as percentage of max seen per car
MIN1 = 15
MIN2 = 50
MIN3 = 75
MIN4 = 90
MIN5 = 95
MINF = 99


##############################################################
#### Here be Dragons #########################################
##############################################################

from pywinusb import hid
from time import sleep, time
from random import randint
import socket, struct, threading

NUM_LEDS      = 5
ALL_LEDS_ON   = (1 << NUM_LEDS) - 1
ALL_LEDS_OFF  = 0x00
FLASH_RATE    = 8  # ~Hz
TRACK_TIMEOUT = 3

# find wheel
filter = hid.HidDeviceFilter(vendor_id = LOGITECH_VID, product_id = WHEEL_PID)
devices = filter.get_devices()
if not devices:
    print ("wheel not found")
    exit(1)

# wheel found; setup
wheel = devices[0]
wheel.open()
reports = wheel.find_output_reports()
report = reports[0]

def setled(bits):
    raw = bytes([0x00, 0xF8, 0x12, bits & 0xFF,  0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])
    report.set_raw_data(raw)
    report.send()

# flash to show connection
# c = 0
# pause = 1 / (FLASH_RATE * 2)
# while c < 5:
#     setled(ALL_LEDS_ON)
#     sleep(pause)
#     setled(ALL_LEDS_OFF)
#     sleep(pause)
#     c += 1

# random garbage to show connection
c = 0
pause = 1 / (FLASH_RATE * 2)
while c < 20:
    setled(randint(0, ALL_LEDS_ON))
    sleep(pause)
    c += 1

setled(ALL_LEDS_OFF)

# setup async controller
ping  = time()
led   = 0
flash = False

def ledupdater():    
    suppress = False
    
    now = time()
    delta = now - ping
    
    # timeout for car leaving track
    if delta > TRACK_TIMEOUT:
        suppress = True
    
    # flashing
    if flash:
        if round(now * FLASH_RATE * 2) % 2:
            suppress = True
    
    if suppress:
        setled(ALL_LEDS_OFF)
    else:
        setled(led)
        
    #print('LEDUpdater', now, delta, flash, suppress)
    # 100 Hz, max OutGauge speed, + smoother flashes
    threading.Timer(0.01, ledupdater).start()

# start async
ledupdater()

# outgauge
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((OUTGAUGE_HOST, OUTGAUGE_PORT))

highest = 1
lastcar = ''

# main outgauge loop (no data when out of track)
while True:
    
    # receive (blocking)
    data = sock.recv(256)
    ping = time()

    if not data:
        print('lost connection')
        break
  
    # unpack
    if OUTGAUGE_HAS_ID:
        outgauge_pack = struct.unpack('I3sxH2B7f2I3f15sx15sxi', data)   # no ID set
    else:
        outgauge_pack = struct.unpack('I3sxH2B7f2I3f15sx15sx', data)   # ID set
    car = outgauge_pack[1]
    rpm = outgauge_pack[6]
    
    # reset range on car change
    if car != lastcar:
        lastcar = car
        highest = 1

    # track maximum
    if rpm > highest:
        highest = rpm
        
    # set variables for updater
    ratio = (rpm / highest) * 100
    led = 0
    flash = False
    if ratio > MINF:
        flash = True
        led = (1 << NUM_LEDS) - 1
    elif ratio > MIN5:
        led = (1 << NUM_LEDS) - 1
    elif ratio > MIN4:
        led = (1 << (NUM_LEDS - 1)) - 1
    elif ratio > MIN3:
        led = (1 << (NUM_LEDS - 2)) - 1
    elif ratio > MIN2:
        led = (1 << (NUM_LEDS - 3)) - 1
    elif ratio > MIN1:
        led = (1 << (NUM_LEDS - 4)) - 1

# end
wheel.close()
sock.close()

#     time = outgauge_pack[0]
#     flags = outgauge_pack[2]
#     gear = outgauge_pack[3]
#     speed = outgauge_pack[5]
#     turbo = outgauge_pack[7]
#     engtemp = outgauge_pack[8]
#     fuel = outgauge_pack[9]
#     oilpressure = outgauge_pack[10]
#     oiltemp = outgauge_pack[11]
#     dashlights = outgauge_pack[12]
#     showlights = outgauge_pack[13]
#     throttle = outgauge_pack[14]
#     brake = outgauge_pack[15]
#     clutch = outgauge_pack[16]
#     display1 = outgauge_pack[17]
#     display2 = outgauge_pack[18]

#     ID = outgauge_pack[19]  # OPTIONAL will break unpack if incorrect 

