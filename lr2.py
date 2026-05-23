import math
import random
import logging
import json

log=logging.getLogger('rza')
log.setLevel(logging.DEBUG)

file_handler=logging.FileHandler('rza.log', mode='w', encoding='utf-8')
file_handler.setLevel(logging.DEBUG)

console_handler=logging.StreamHandler()
console_handler.setLevel(logging.DEBUG)

formatter=logging.Formatter('%(levelname)s - %(message)s')
file_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

log.addHandler(file_handler)
log.addHandler(console_handler)

class Fault:
    def __init__(self, ikz3: float):
        self.ikz3=ikz3
    def ikz(self):
        pass
    def name(self):
        pass

class K3(Fault):
    def ikz(self):
        return self.ikz3
    def name(self):
        return "Трёхфазное КЗ"

class K2(Fault):
    def ikz(self):
        return self.ikz3 * math.sqrt(3) / 2 * random.uniform(0.9, 1)
    def name(self):
        return "Двухфазное КЗ"

class K11(Fault):
    def ikz(self):
        return self.ikz3*random.uniform(0.8, 1.1)
    def name(self):
        return "Двухфазное КЗ на землю"

class K1(Fault):
    def ikz(self):
        return self.ikz3*random.uniform(0.5, 0.9)
    def name(self):
        return "Однофазное КЗ"

class Vitkovoe(Fault):
    def ikz(self):
        return self.ikz3*random.uniform(0.05, 0.1)
    def name(self):
        return "Витковое КЗ"

class RZA:
    def __init__(self, name:str, current_ustavka:float, fail_percent:float, time_ustavka:int):
        self.name=name
        self.current_ustavka=current_ustavka
        self.fail_percent=fail_percent
        self.time_ustavka=time_ustavka
    def is_failed(self):
        return random.uniform(0, 100)<self.fail_percent
    def working(self, ikz:float, t:int):
        pass

class MainRZA(RZA):
    def working(self, ikz:float, t:int):
        if self.is_failed()==True:
            log.warning(f"Отказ основной защиты: {self.name}")
            return False
        else:
            if ikz>=self.current_ustavka:
                log.info(f"Сработала основная защита: {self.name}, Iкз={ikz:.0f} А")
                return True
            else:
                return False

class ReserveRZA(RZA):
    def working(self, ikz:float, t:int):
        if self.is_failed()==True:
            log.warning(f"Отказ резервной защиты: {self.name}")
            return False
        else:
            if ikz>=self.current_ustavka and t>=self.time_ustavka:
                log.info(f"Сработала резервная защита: {self.name}, Iкз={ikz:.0f} А, t={t} мс")
                return True
            else:
                return False

class Breaker:
    def __init__(self, name:str):
        self.name=name
        self.position=True
    def position_off(self):
        self.position=False
        log.info(f"Отключен выключатель {self.name}")
    def position_reset(self):
        self.position = True

class Equipment:
    def __init__(self, name:str, main_rza, reserve_rza, breakers:list):
        self.name=name
        self.main_rza=main_rza
        self.reserve_rza=reserve_rza
        self.breakers=breakers
    def rand_ikz(self):
        pass
    def breaker_off(self):
        pass

class Transformer(Equipment):
    def rand_ikz(self):
        return random.uniform(1000, 6000)
    def breaker_off(self):
        self.breakers[0].position_off()  #0-ВН, 1-СН, 2-НН

class Bus(Equipment):
    def rand_ikz(self):
        return random.uniform(500, 12000)
    def breaker_off(self):
        self.breakers[0].position_off()

class Line(Equipment):
    def rand_ikz(self):
        return random.uniform(500, 10000)
    def breaker_off(self):
        self.breakers[0].position_off()
    def self_clear(self):
        return random.uniform(0, 100) < 15

def read_rza_for_one_equip(a):
    main=a["main"]
    reserve=a["reserve"]
    return (MainRZA(main["name"], main["current_ustavka"], main["fail_percent"], main["time_ustavka"]), ReserveRZA(reserve["name"], reserve["current_ustavka"], reserve["fail_percent"], reserve["time_ustavka"]))

with open("RZA.json", encoding="utf-8") as f:
    listofrza=json.load(f)["protections"]

#АТ1
q_at1_vn=Breaker("Q_AT1_VN")
q_at1_sn=Breaker("Q_AT1_SN")
q_at1_nn=Breaker("Q_AT1_NN")
#АТ2
q_at2_vn=Breaker("Q_AT2_VN")
q_at2_sn=Breaker("Q_AT2_SN")
q_at2_nn=Breaker("Q_AT2_NN")
#ВЛ 220 кВ
q_vl220_1=Breaker("Q_VL220_1")
q_vl220_2=Breaker("Q_VL220_2")
#ВЛ 110 кВ
q_vl110_1=Breaker("Q_VL110_1")
q_vl110_2=Breaker("Q_VL110_2")
q_vl110_3=Breaker("Q_VL110_3")
#ВЛ 10 кВ
q_vl10_1=Breaker("Q_VL10_1")
q_vl10_2=Breaker("Q_VL10_2")
q_vl10_3=Breaker("Q_VL10_3")

items = []

items.append(Transformer("AT1", *read_rza_for_one_equip(listofrza[0]), [q_at1_vn]))
items.append(Transformer("AT2", *read_rza_for_one_equip(listofrza[1]), [q_at2_vn]))

items.append(Bus("BUS_VN1", *read_rza_for_one_equip(listofrza[2]), [q_vl220_1]))
items.append(Bus("BUS_VN2", *read_rza_for_one_equip(listofrza[3]), [q_vl220_2]))

items.append(Bus("BUS_SN1", *read_rza_for_one_equip(listofrza[4]), [q_at1_sn]))
items.append(Bus("BUS_SN2", *read_rza_for_one_equip(listofrza[5]), [q_at2_sn]))

items.append(Bus("BUS_NN1", *read_rza_for_one_equip(listofrza[6]), [q_at1_nn]))
items.append(Bus("BUS_NN2", *read_rza_for_one_equip(listofrza[7]), [q_at2_nn]))

items.append(Line("VL_220_1", *read_rza_for_one_equip(listofrza[8]),  [q_vl220_1]))
items.append(Line("VL_220_2", *read_rza_for_one_equip(listofrza[9]),  [q_vl220_2]))

items.append(Line("VL_110_1", *read_rza_for_one_equip(listofrza[10]), [q_vl110_1]))
items.append(Line("VL_110_2", *read_rza_for_one_equip(listofrza[11]), [q_vl110_2]))
items.append(Line("VL_110_3", *read_rza_for_one_equip(listofrza[12]), [q_vl110_3]))

items.append(Line("VL_10_1", *read_rza_for_one_equip(listofrza[13]), [q_vl10_1]))
items.append(Line("VL_10_2", *read_rza_for_one_equip(listofrza[14]), [q_vl10_2]))
items.append(Line("VL_10_3", *read_rza_for_one_equip(listofrza[15]), [q_vl10_3]))

stats={"main": 0, "reserve": 0, "self_clear": 0, "miss": 0}
log.info(f"ПС 220/110/10 кВ  ({len(items)} объектов)")
i=0
n=15
while i<n:
    i+=1
    log.info(f"Итерация {i}/15")
    for equipment in items:
        for breaker in equipment.breakers:
            breaker.position_reset()
    random_object=random.choice(items) #выбирается оборудование из списка items (random_object=Transformer)
    if isinstance(random_object, Transformer):
        faults = [K3, K2, K11, K1, Vitkovoe]
    else:
        faults = [K3, K2, K11, K1]
    random_fault=random.choice(faults) #выбирается повреждение из списка faults (random_fault=K2)
    random_i3=random_object.rand_ikz() #считается ток 3ф КЗ для выбранного оборудования (random_i3=Transformer.rand_ikz())
    fault=random_fault(random_i3) #создается повреждение с током 3ф кз (fault=K2(Transformer.rand_ikz()))
    ikz=fault.ikz()  #считается ток КЗ с учетом повреждения (ikz=K2(Transformer.rand_ikz()).ikz())

    log.info(f"Объект: {random_object.name}, {fault.name()}, Iкз={ikz:.0f} А")
    if isinstance(random_object, Line)==True and random_object.self_clear()==True:
        log.info("КЗ самоустранилось на ВЛ")
        stats["self_clear"]+=1
        continue
    KZ_cleared=False
    t=0
    while t<=2000 and not KZ_cleared:
        if t == 0:
            if random_object.main_rza.working(ikz,t)==True:
                random_object.breaker_off()
                stats["main"]+=1
                KZ_cleared=True
        if not KZ_cleared and t==random_object.reserve_rza.time_ustavka:
            if random_object.reserve_rza.working(ikz,t)==True:
                random_object.breaker_off()
                stats["reserve"]+=1
                KZ_cleared=True
        t += 50
    if not KZ_cleared:
        log.error(f"КЗ не устранено на {random_object.name}")
        stats["miss"]+=1
log.info("СТАТИСТИКА")
log.info(f"Основная защита:{stats['main']}")
log.info(f"Резервная защита:{stats['reserve']}")
log.info(f"Самоустранений:{stats['self_clear']}")
log.info(f"Не устранено:{stats['miss']}")