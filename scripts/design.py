"""Smart Surgical Toolhead - single source of truth: parts, nets, sheet position, board position.

P(ref, symbol, value, footprint, mpn, {pin: net}, sch=(col,row,rot), pcb=(x,y,rot,side))
  sch: in 2.54 mm grid units.  pcb: mm from the board's top-left corner. side T/B.
  net None = deliberately not connected.
Robot side:   GNDP, +24V, +5V, CAN bus.     Patient side: GNDS, +3V7_ISO, +3V3, everything else.
"""
NAME = "smart_surgical_toolhead"
W, H = 45.0, 35.0
BAR_L, BAR_R = 17.2, 25.4          # copper-free isolation barrier, x range (8.2 mm)
ROBOT_NETS = ["VIN_RAW", "VIN_F", "+24V", "+5V", "GNDP", "BUCK_SW", "BUCK_CB", "BUCK_FB",
              "CAN_H", "CAN_L", "CAN_TERM",
              "MOT_A", "MOT_B", "MOT_ILIM", "MOT_IN1_R", "MOT_IN2_R"]
ROBOT_REFS = ["J1", "F1", "D1", "D2", "D3", "D4", "U1", "L1", "JP1", "TP1", "TP2", "H1", "H2",
              "U12", "J4", "D5"]
POWER_NETS = ["VIN_RAW", "VIN_F", "+24V", "+5V", "GNDP", "BUCK_SW", "+3V7_ISO", "+3V3", "GNDS", "MOT_A", "MOT_B"]

R4 = "Resistor_SMD:R_0402_1005Metric"
C4 = "Capacitor_SMD:C_0402_1005Metric"
C6 = "Capacitor_SMD:C_0603_1608Metric"
C8 = "Capacitor_SMD:C_0805_2012Metric"
TP = "TestPoint:TestPoint_Pad_D1.0mm"
GH = "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal"
parts = []


def P(ref, sym, val, fp, mpn, nets, sch, pcb):
    parts.append(dict(ref=ref, sym=sym, val=val, fp=fp, mpn=mpn,
                      nets={str(k): v for k, v in nets.items()}, sch=sch, pcb=pcb))


def R(ref, val, a, b, sch, pcb, fp=R4, mpn=""):
    P(ref, "Device:R", val, fp, mpn or f"{val} 1% {fp.split('_')[2]}", {1: a, 2: b}, sch, pcb)


def C(ref, val, a, b, sch, pcb, fp=C4, mpn=""):
    P(ref, "Device:C", val, fp, mpn or f"{val} {fp.split('_')[2]}", {1: a, 2: b}, sch, pcb)


# ------------------------------------------------------------- robot side: input, 5 V buck, CAN
P("J1", "Connector_Generic:Conn_02x04_Top_Bottom", "24V + CAN",
  "Connector_Molex:Molex_Micro-Fit_3.0_43045-0812_2x04_P3.00mm_Vertical", "Molex 43045-0812",
  {1: "CAN_H", 2: "CAN_L", 3: "VIN_RAW", 4: "VIN_RAW", 5: "GNDP", 6: None, 7: "GNDP", 8: "GNDP"},
  (16, 18, 0), (3.6, 22.0, 90, "T"))
P("F1", "Device:Polyfuse", "0.5A hold 60V", "Fuse:Fuse_1812_4532Metric", "Littelfuse 1812L050/60",
  {1: "VIN_RAW", 2: "VIN_F"}, (16, 26, 90), (11.0, 3.0, 180, "B"))
P("D2", "Device:D_Zener", "SMAJ26A", "Diode_SMD:D_SMA", "Littelfuse SMAJ26A",
  {1: "VIN_F", 2: "GNDP"}, (28, 28, 270), (10.6, 7.1, 0, "B"))
P("D1", "Device:D_Schottky", "PMEG6010CEH", "Diode_SMD:D_SOD-123F", "Nexperia PMEG6010CEH",
  {1: "+24V", 2: "VIN_F"}, (37, 26, 180), (15.85, 4.4, 270, "B"))
C("C1", "4.7uF 50V", "+24V", "GNDP", (14, 38, 0), (12.9, 19.1, 0, "B"),
  "Capacitor_SMD:C_1206_3216Metric", "4.7uF 50V X7R 1206")
C("C2", "100nF 50V", "+24V", "GNDP", (20, 38, 0), (13.0, 17.0, 0, "B"), C6, "100nF 50V X7R 0603")
P("U1", "SST:LMR16006X", "LMR16006XDDCR", "Package_TO_SOT_SMD:SOT-23-6", "TI LMR16006XDDCR",
  {1: "BUCK_CB", 2: "GNDP", 3: "BUCK_FB", 4: None, 5: "+24V", 6: "BUCK_SW"},
  (33, 38, 0), (14.9, 14.1, 0, "B"))
C("C3", "100nF", "BUCK_CB", "BUCK_SW", (47, 34, 90), (15.2, 11.82, 0, "B"), C4, "100nF 16V X7R 0402")
P("D3", "Device:D_Schottky", "PMEG6010CEH", "Diode_SMD:D_SOD-123F", "Nexperia PMEG6010CEH",
  {1: "BUCK_SW", 2: "GNDP"}, (45, 40, 270), (14.95, 10.1, 180, "B"))
P("L1", "Device:L", "22uH", "Inductor_SMD:L_Bourns-SRN4018", "Bourns SRN4018-220M",
  {1: "BUCK_SW", 2: "+5V"}, (54, 38, 90), (10.0, 13.1, 0, "B"))
R("R1", "54.9k", "+5V", "BUCK_FB", (16, 48, 90), (16.4, 19.1, 270, "B"))
R("R2", "10k", "BUCK_FB", "GNDP", (27, 51, 0), (16.4, 17.0, 90, "B"))
C("C4", "22uF 10V", "+5V", "GNDP", (44, 50, 0), (8.8, 17.3, 90, "B"), C8, "22uF 10V X5R 0805")
C("C5", "22uF 10V", "+5V", "GNDP", (50, 50, 0), (8.8, 21.0, 90, "B"), C8, "22uF 10V X5R 0805")
P("D4", "Power_Protection:NUP2105L", "NUP2105L", "Package_TO_SOT_SMD:SOT-23", "onsemi NUP2105LT1G",
  {1: "CAN_H", 2: "CAN_L", 3: "GNDP"}, (20, 62, 0), (12.5, 23.6, 0, "T"))
R("R3", "120R", "CAN_H", "CAN_TERM", (38, 60, 90), (12.1, 27.0, 0, "T"),
  "Resistor_SMD:R_0805_2012Metric", "120R 1% 0805")
P("JP1", "Jumper:SolderJumper_2_Open", "CAN TERM",
  "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", "-", {1: "CAN_TERM", 2: "CAN_L"},
  (38, 65, 0), (12.3, 29.6, 0, "T"))
P("TP1", "Connector:TestPoint", "+5V", TP, "-", {1: "+5V"}, (53, 60, 0), (8.9, 32.9, 0, "T"))
P("TP2", "Connector:TestPoint", "GNDP", TP, "-", {1: "GNDP"}, (53, 66, 0), (11.2, 32.9, 0, "T"))

# ------------------------------------------------------------- isolation barrier
P("U2", "SST:UCC12050", "UCC12050DVE", "SST:SOIC-16W_HV_8.1mm", "TI UCC12050DVER",
  {1: "+5V", 2: "GNDP", 3: "+5V", 4: "GNDP", 5: None, 6: "GNDP", 7: "GNDP", 8: "GNDP",
   9: "GNDS", 10: "GNDS", 11: "GNDS", 12: "GNDS", 13: "VISO_SEL", 14: "+3V7_ISO", 15: "GNDS", 16: "GNDS"},
  (72, 30, 0), (21.3, 10.9, 0, "T"))
P("U3", "SST:ISO1042DW", "ISO1042DW", "SST:SOIC-16W_HV_8.1mm", "TI ISO1042DWR",
  {1: "+3V3", 2: "GNDS", 3: "CAN_TX", 4: "GNDS", 5: "CAN_RX", 6: "GNDS", 7: "GNDS", 8: "GNDS",
   9: "GNDP", 10: "GNDP", 11: "+5V", 12: "CAN_L", 13: "CAN_H", 14: "GNDP", 15: "GNDP", 16: "+5V"},
  (72, 56, 0), (21.3, 22.1, 180, "T"))
C("C6", "10uF 10V", "+5V", "GNDP", (58, 76, 0), (13.0, 8.5, 90, "T"), C8, "10uF 10V X7R 0805")
C("C7", "100nF", "+5V", "GNDP", (64, 76, 0), (14.7, 8.4, 90, "T"))
C("C10", "100nF", "+5V", "GNDP", (52, 76, 0), (14.4, 26.4, 90, "T"))
C("C11", "100nF", "+5V", "GNDP", (46, 76, 0), (14.4, 19.6, 90, "T"))
C("C8", "10uF 10V", "+3V7_ISO", "GNDS", (85, 76, 0), (29.3, 8.6, 90, "T"), C8, "10uF 10V X7R 0805")
C("C9", "100nF", "+3V7_ISO", "GNDS", (90, 76, 0), (27.85, 8.4, 90, "T"))
C("C12", "100nF", "+3V3", "GNDS", (95, 76, 0), (28.1, 25.3, 90, "T"))
R("R4", "100k", "VISO_SEL", "GNDS", (91, 24, 90), (28.45, 11.9, 0, "T"))

# ------------------------------------------------------------- patient side: 3V3, MCU
P("U4", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5", "Diodes AP2112K-3.3TRG1",
  {1: "+3V7_ISO", 2: "GNDS", 3: "+3V7_ISO", 4: None, 5: "+3V3"}, (100, 16, 0), (32.65, 9.5, 0, "T"))
C("C13", "1uF", "+3V7_ISO", "GNDS", (90, 34, 0), (32.65, 7.17, 180, "T"), C4, "1uF 10V X7R 0402")
C("C14", "10uF 10V", "+3V3", "GNDS", (96, 34, 0), (36.0, 9.0, 270, "T"), C8, "10uF 10V X7R 0805")
P("U5", "MCU_ST_STM32F4:STM32F413CHUx", "STM32F413CHU6",
  "Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm", "ST STM32F413CHU6",
  {1: "+3V3", 2: None, 3: None, 4: None, 5: "OSC_IN", 6: "OSC_OUT", 7: "NRST", 8: "GNDS", 9: "+3V3",
   10: "MOT_IN1", 11: "MOT_IN2", 12: None, 13: "NAU_DRDY", 14: "IMU_INT1", 15: None, 16: "TOF_XSHUT", 17: None,
   18: "LED_STAT", 19: "LED_FLT", 20: None, 21: None, 22: "VCAP1", 23: "GNDS", 24: "+3V3", 25: "LIM1",
   26: "LIM2", 27: None, 28: "TOF_INT", 29: None, 30: None, 31: None, 32: None, 33: None, 34: "SWDIO",
   35: "GNDS", 36: "+3V3", 37: "SWCLK", 38: None, 39: None, 40: None, 41: None, 42: "I2C_SCL",
   43: "I2C_SDA", 44: "BOOT0", 45: "CAN_RX", 46: "CAN_TX", 47: "GNDS", 48: "+3V3", 49: "GNDS"},
  (120, 34, 0), (33.0, 17.6, 90, "T"))
for r, x, sx, pcb in [("C15", "100nF", 102, (27.8, 15.6, 90, "B")), ("C16", "100nF", 107, (35.7, 22.6, 0, "B")),
                      ("C17", "100nF", 112, (37.8, 13.4, 90, "B")), ("C18", "100nF", 117, (27.8, 21.6, 90, "B")),
                      ("C19", "100nF", 122, (33.6, 22.6, 0, "B"))]:
    C(r, x, "+3V3", "GNDS", (sx, 76, 0), pcb)
C("C20", "1uF", "+3V3", "GNDS", (127, 76, 0), (31.2, 22.6, 0, "B"), C4, "1uF 10V X7R 0402")
C("C21", "4.7uF", "+3V3", "GNDS", (132, 76, 0), (27.9, 18.6, 90, "B"), C6, "4.7uF 10V X7R 0603")
C("C22", "4.7uF", "VCAP1", "GNDS", (104, 62, 0), (38.0, 16.0, 90, "B"), C6, "4.7uF 10V X7R 0603")
C("C23", "100nF", "NRST", "GNDS", (110, 62, 0), (33.9, 22.7, 0, "T"))
R("R5", "10k", "BOOT0", "GNDS", (120, 60, 90), (29.6, 20.0, 90, "B"))
P("Y1", "Device:Crystal_GND24", "8MHz 10ppm", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "8 MHz 3225 CL=10pF",
  {1: "OSC_IN", 2: "GNDS", 3: "OSC_OUT", 4: "GNDS"}, (124, 66, 0), (32.0, 25.8, 0, "T"))
C("C24", "12pF", "OSC_IN", "GNDS", (136, 64, 0), (29.2, 25.2, 90, "T"), C4, "12pF 50V C0G 0402")
C("C25", "12pF", "OSC_OUT", "GNDS", (142, 64, 0), (35.0, 25.8, 90, "T"), C4, "12pF 50V C0G 0402")
R("R6", "1k", "LED_STAT", "LED1_A", (103, 84, 90), (38.2, 28.6, 90, "B"))
P("LED1", "Device:LED", "GREEN", "LED_SMD:LED_0603_1608Metric", "0603 green", {1: "GNDS", 2: "LED1_A"},
  (117, 84, 180), (39.9, 9.0, 0, "T"))
R("R7", "1k", "LED_FLT", "LED2_A", (103, 88, 90), (36.6, 28.6, 90, "B"))
P("LED2", "Device:LED", "RED", "LED_SMD:LED_0603_1608Metric", "0603 red", {1: "GNDS", 2: "LED2_A"},
  (117, 88, 180), (39.9, 11.0, 0, "T"))
for r, n, col, pcb in [("TP3", "SWDIO", 128, (28.0, 30.0, 0, "B")), ("TP4", "SWCLK", 133, (30.2, 30.0, 0, "B")),
                       ("TP5", "NRST", 138, (32.4, 30.0, 0, "B")), ("TP6", "+3V3", 143, (28.0, 32.4, 0, "B")),
                       ("TP7", "GNDS", 148, (30.2, 32.4, 0, "B"))]:
    P(r, "Connector:TestPoint", n, TP, "-", {1: n}, (col, 87, 0), pcb)

# ------------------------------------------------------------- patient side: sensors, connectors
P("J3", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "LOAD CELL", GH, "JST SM04B-GHS-TB",
  {1: "AVDD", 2: "LC_SP", 3: "LC_SN", 4: "GNDS", "MP": "GNDS"}, (152, 14, 180), (32.5, 3.4, 180, "T"))
R("R8", "47R", "LC_SP", "LC_SP_F", (136, 11, 90), (33.4, 1.6, 0, "B"))
R("R9", "47R", "LC_SN", "LC_SN_F", (136, 15, 90), (31.0, 1.6, 0, "B"))
C("C26", "100nF", "LC_SP_F", "LC_SN_F", (136, 19, 90), (31.0, 2.9, 0, "B"), C4, "100nF 25V X7R 0402")
P("U6", "SST:NAU7802", "NAU7802SGI", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "Nuvoton NAU7802SGI",
  {1: "AVDD", 2: "LC_SN_F", 3: "LC_SP_F", 4: "NAU_CFN", 5: "NAU_CFP", 6: "NAU_VBG", 7: "GNDS", 8: "GNDS",
   9: "GNDS", 10: None, 11: None, 12: "NAU_DRDY", 13: "I2C_SCL", 14: "I2C_SDA", 15: "+3V3", 16: "AVDD"},
  (148, 28, 0), (33.6, 7.4, 90, "B"))
C("C27", "330pF", "NAU_CFP", "NAU_CFN", (136, 40, 90), (33.6, 2.9, 0, "B"), C4, "330pF 50V C0G 0402")
C("C28", "100nF", "NAU_VBG", "GNDS", (134, 48, 0), (36.0, 2.9, 180, "B"))
C("C29", "1uF", "AVDD", "GNDS", (140, 48, 0), (28.4, 2.9, 0, "B"), C4, "1uF 10V X7R 0402")
C("C30", "100nF", "+3V3", "GNDS", (146, 48, 0), (30.9, 11.8, 180, "B"))
P("U10", "Power_Protection:SRV05-4", "SRV05-4", "Package_TO_SOT_SMD:SOT-23-6", "Littelfuse SRV05-4HTG",
  {1: "LC_SP", 2: "GNDS", 3: "LC_SN", 4: "AVDD", 5: "+3V3", 6: None}, (152, 58, 0), (41.6, 9.6, 0, "B"))
P("U7", "Sensor_Distance:VL53L0CXV0DH1", "VL53L0X", "OptoDevice:ST_VL53L0X", "ST VL53L0CXV0DH/1",
  {1: "+3V3", 2: "GNDS", 3: "GNDS", 4: "GNDS", 5: "TOF_XSHUT", 6: "GNDS", 7: "TOF_INT", 8: None,
   9: "I2C_SDA", 10: "I2C_SCL", 11: "+3V3", 12: "GNDS"}, (108, 100, 0), (42.6, 25.4, 90, "T"))
C("C31", "100nF", "+3V3", "GNDS", (123, 100, 0), (40.4, 26.6, 90, "T"))
C("C32", "4.7uF", "+3V3", "GNDS", (128, 100, 0), (43.0, 22.2, 0, "B"), C6, "4.7uF 10V X7R 0603")
R("R10", "10k", "+3V3", "TOF_XSHUT", (91, 94, 90), (42.6, 24.2, 0, "B"))
R("R11", "10k", "+3V3", "TOF_INT", (91, 98, 90), (42.6, 25.6, 0, "B"))
R("R12", "2.2k", "+3V3", "I2C_SCL", (91, 102, 90), (35.4, 11.8, 0, "B"))
R("R13", "2.2k", "+3V3", "I2C_SDA", (91, 106, 90), (33.2, 11.8, 0, "B"))
P("U8", "SST:BMI270", "BMI270", "Package_LGA:Bosch_LGA-14_3x2.5mm_P0.5mm", "Bosch BMI270",
  {1: "GNDS", 2: None, 3: None, 4: "IMU_INT1", 5: "+3V3", 6: "GNDS", 7: "GNDS", 8: "+3V3", 9: None,
   10: None, 11: None, 12: "+3V3", 13: "I2C_SCL", 14: "I2C_SDA"}, (148, 100, 0), (33.0, 25.8, 0, "B"))
C("C33", "100nF", "+3V3", "GNDS", (133, 100, 0), (30.0, 25.4, 90, "B"))
C("C34", "100nF", "+3V3", "GNDS", (137, 100, 0), (36.0, 25.6, 90, "B"))
P("J2", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "LIMITS", GH, "JST SM04B-GHS-TB",
  {1: "+3V3", 2: "LIM1_IN", 3: "LIM2_IN", 4: "GNDS", "MP": "GNDS"}, (118, 114, 180), (41.6, 17.4, 90, "T"))
R("R14", "10k", "+3V3", "LIM1_IN", (91, 112, 90), (41.6, 13.6, 90, "B"))
R("R15", "10k", "+3V3", "LIM2_IN", (91, 116, 90), (42.8, 13.6, 90, "B"))
R("R16", "1k", "LIM1_IN", "LIM1", (91, 120, 90), (41.6, 16.2, 90, "B"))
R("R17", "1k", "LIM2_IN", "LIM2", (91, 124, 90), (42.8, 16.2, 90, "B"))
C("C35", "100nF", "LIM1", "GNDS", (100, 126, 0), (41.6, 18.8, 90, "B"))
C("C36", "100nF", "LIM2", "GNDS", (106, 126, 0), (42.8, 18.8, 90, "B"))
P("J5", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "TOOL ID I2C", GH, "JST SM04B-GHS-TB",
  {1: "GNDS", 2: "+3V3", 3: "I2C_SDA", 4: "I2C_SCL", "MP": "GNDS"}, (118, 124, 180), (33.2, 31.6, 0, "T"))
P("U9", "Power_Protection:SRV05-4", "SRV05-4", "Package_TO_SOT_SMD:SOT-23-6", "Littelfuse SRV05-4HTG",
  {1: "LIM1_IN", 2: "GNDS", 3: "LIM2_IN", 4: "I2C_SDA", 5: "+3V3", 6: "I2C_SCL"}, (136, 118, 0),
  (35.4, 32.0, 90, "B"))

# ------------------------------------------------------------- motor drive (robot side, commanded through U11)
P("U11", "SST:ISO7720FDWV", "ISO7720FDWV", "Package_SO:SOIC-8_7.5x5.85mm_P1.27mm", "TI ISO7720FDWVR",
  {1: "+3V3", 2: "MOT_IN1", 3: "MOT_IN2", 4: "GNDS", 5: "GNDP", 6: "MOT_IN2_R", 7: "MOT_IN1_R", 8: "+5V"},
  (72, 98, 0), (21.3, 31.1, 180, "T"))
C("C41", "100nF", "+5V", "GNDP", (58, 104, 0), (13.6, 33.0, 270, "T"))
C("C42", "100nF", "+3V3", "GNDS", (86, 104, 0), (26.4, 32.6, 90, "B"))
R("R18", "10k", "MOT_IN1", "GNDS", (92, 122 + 10, 0), (30.2, 28.2, 0, "B"))
R("R19", "10k", "MOT_IN2", "GNDS", (98, 122 + 10, 0), (32.6, 28.2, 0, "B"))
P("U12", "Driver_Motor:DRV8871DDA", "DRV8871DDA",
  "SST:HTSOP-8_DRV8871_3via", "TI DRV8871DDAR",
  {1: "GNDP", 2: "MOT_IN2_R", 3: "MOT_IN1_R", 4: "MOT_ILIM", 5: "+24V", 6: "MOT_A", 7: "GNDP", 8: "MOT_B", 9: "GNDP"},
  (40, 98, 0), (12.6, 25.6, 0, "B"))
R("R20", "200k", "MOT_ILIM", "GNDP", (28, 108, 0), (16.64, 29.3, 90, "B"))
C("C37", "10uF 50V", "+24V", "GNDP", (12, 98, 0), (4.5, 25.9, 0, "B"), "Capacitor_SMD:C_1210_3225Metric", "10uF 50V X7R 1210")
C("C38", "100nF 50V", "+24V", "GNDP", (18, 98, 0), (7.6, 27.4, 90, "B"), C6, "100nF 50V X7R 0603")
C("C39", "10uF 50V", "+24V", "GNDP", (24, 98, 0), (9.45, 6.4, 0, "T"), "Capacitor_SMD:C_1210_3225Metric", "10uF 50V X7R 1210")
P("D5", "Device:D_Zener", "SMAJ26A", "Diode_SMD:D_SMA", "Littelfuse SMAJ26A",
  {1: "+24V", 2: "GNDP"}, (30, 94, 270), (10.8, 2.9, 0, "T"))
P("J4", "Connector_Generic_MountingPin:Conn_01x02_MountingPin", "MOTOR 24V 0.3A",
  "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal", "JST SM02B-GHS-TB",
  {1: "MOT_A", 2: "MOT_B", "MP": "GNDP"}, (58, 94, 0), (12.6, 31.65, 0, "B"))

# ------------------------------------------------------------- patient side: temperature, calibration / serial number memory
P("U13", "SST:TMP117DRV", "TMP117AIDRV", "Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm", "TI TMP117AIDRVR",
  {1: "I2C_SCL", 2: "GNDS", 3: None, 4: "GNDS", 5: "+3V3", 6: "I2C_SDA", 7: "GNDS"}, (118, 138, 0), (39.7, 13.1, 0, "B"))
C("C43", "100nF", "+3V3", "GNDS", (130, 138, 0), (39.85, 15.2, 0, "B"))
P("U14", "Memory_EEPROM:AT24CS02-STUM", "AT24CS02", "Package_TO_SOT_SMD:SOT-23-5", "Microchip AT24CS02-STUM-T",
  {1: "I2C_SCL", 2: "GNDS", 3: "I2C_SDA", 4: "+3V3", 5: "GNDS"}, (142, 138, 0), (39.3, 19.7, 90, "B"))
C("C44", "100nF", "+3V3", "GNDS", (152, 138, 0), (39.4, 22.6, 0, "B"))

# ------------------------------------------------------------- mechanical
for i, (x, y) in enumerate([(3.5, 3.5), (3.5, 31.5), (41.5, 3.5), (41.5, 31.5)], 1):
    P(f"H{i}", "Mechanical:MountingHole", "M3 " + ("robot" if i < 3 else "INSULATED"),
      "MountingHole:MountingHole_3.2mm_M3", "-", {}, (16 + 11 * (i - 1), 126, 0), (x, y, 0, "T"))
# net, sheet column, sheet row
FLAGS = [("VIN_RAW", 9, 23), ("+24V", 26, 33), ("+5V", 60, 46), ("GNDP", 10, 68), ("+3V7_ISO", 92, 27), ("GNDS", 98, 70), ("AVDD", 143, 7)]
GROUNDS = [("GNDP", 14, 74), ("GNDP", 14, 110), ("GNDS", 98, 82)]

# solid copper areas on B.Cu for the buck converter's high-current nodes
POURS = [
    ("BUCK_SW", [(10.8, 11.2), (12.9, 9.5), (14.15, 9.5), (14.15, 11.4), (15.0, 11.4), (15.0, 12.2), (14.5, 12.6), (14.5, 13.5), (12.4, 13.5), (12.4, 14.9), (10.8, 14.9)]),
    ("+24V", [(12.5, 13.75), (14.5, 13.75), (14.5, 14.4), (12.88, 14.4), (12.88, 15.6), (14.4, 15.6), (15.2, 17.9), (15.2, 20.1), (13.6, 20.1), (13.6, 17.9), (13.2, 17.5), (13.2, 16.35), (12.5, 16.1)]),
    ("+5V", [(7.75, 11.3), (9.3, 11.3), (9.3, 16.8), (8.0, 16.8), (7.75, 15.0)]),
]
