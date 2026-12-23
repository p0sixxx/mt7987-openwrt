# OpenWrt 25.12.x для Hiveton H5000M и GL.iNet Beryl 7

Сборка ванильной OpenWrt с исправлениями, которых пока нет в официальном релизе 25.12,
для двух устройств на одной платформе:

| Устройство | Профиль | SoC / WiFi | Порты | Память |
| --- | --- | --- | --- | --- |
| **Hiveton / AirPi H5000M** | `hiveton_h5000m` | MT7987A + MT7992 (BE5000) | `eth0` RTL8221B — LAN, `eth1` встроенный 2.5G — WAN; M.2 под 5G-модем | eMMC 8 ГБ, RAM 1–4 ГБ |
| **GL.iNet Beryl 7 (GL-MT3600BE)** | `glinet_gl-mt3600be` | MT7987A + MT7990 (BE3600) | `eth0` RTL8221B — WAN, `eth1` встроенный 2.5G — LAN; USB 3.0 | SPI-NAND 512 МБ, RAM 512 МБ |

У обоих одинаковые `mt7987.dtsi` (вентилятор, термозоны), драйвер WiFi `mt7996e`
и RTL8221B на `eth0`, поэтому набор правок общий. Устройство выбирается при запуске workflow.

Главный принцип: **ядро официальное, байт в байт.** Отличается только device tree внутри
FIT-образа ядра и набор пакетов в rootfs. Поэтому vermagic совпадает с релизом, и любые
`kmod-*` ставятся из официальных репозиториев OpenWrt через `apk`, как на обычной прошивке.

---

## Готовые прошивки

В образы для обеих моделей включён русский перевод Fan Control (`luci-i18n-h5000m-fancontrol-ru`). Чтобы увидеть перевод, выберите **Русский** в **System → System → Language and Style** и сохраните настройки. Версия самого Fan Control — 2.1.0-r1.

Прошивка 25.12.7-p0six проверена на GL.iNet Beryl 7 (GL-MT3600BE) и Hiveton / AirPi H5000M. На обоих устройствах всё работает штатно.

| Устройство | Образ для обновления OpenWrt |
| --- | --- |
| Hiveton / AirPi H5000M | [Скачать sysupgrade.bin](https://github.com/p0sixxx/mt7987-openwrt/releases/download/25.12.7-p0six/openwrt-25.12.7-p0six-mediatek-filogic-hiveton_h5000m-squashfs-sysupgrade.bin) |
| GL.iNet Beryl 7 (GL-MT3600BE) | [Скачать sysupgrade.bin](https://github.com/p0sixxx/mt7987-openwrt/releases/download/25.12.7-p0six/openwrt-25.12.7-p0six-mediatek-filogic-glinet_gl-mt3600be-squashfs-sysupgrade.bin) |

Перед прошивкой сверьте SHA-256 файла с [контрольными суммами релиза](https://github.com/p0sixxx/mt7987-openwrt/releases/download/25.12.7-p0six/SHA256SUMS). Для перехода со штатной прошивки используйте инструкцию ниже для своей модели.

При чистой установке обе точки доступа получают открытый SSID `OpenWrt` и регион `RU`. При обновлении с сохранением настроек сохраняется и прежнее состояние радио. Если обе сети выключены, откройте **Network → Wireless**, нажмите **Enable** для каждой сети, затем **Save & Apply**.

## Содержание

- [Что изменено](#что-изменено)
- [Как это устроено](#как-это-устроено)
- [Сборка](#сборка)
- [Что проверяет CI](#что-проверяет-ci)
- [Артефакты](#артефакты)
- [Первая прошивка со стоковой HigoOS (H5000M)](#первая-прошивка-со-стоковой-higoos-h5000m)
- [Первая прошивка со стоковой GL.iNet (Beryl 7)](#первая-прошивка-со-стоковой-glinet-beryl-7)
- [Обновление](#обновление)
- [Установка только apk на официальную прошивку](#установка-только-apk-на-официальную-прошивку)
- [Проверка после прошивки](#проверка-после-прошивки)
- [Нюансы и известные особенности](#нюансы-и-известные-особенности)
- [Структура репозитория](#структура-репозитория)
- [Когда правки можно убрать](#когда-правки-можно-убрать)
- [Благодарности](#благодарности)

---

## Что изменено

| # | Правка | Проблема в официальной 25.12 | Где |
| --- | --- | --- | --- |
| 1 | **mt76: всегда заполнять TXWI и ставить `MT_CT_INFO_APPLY_TXD`** | Загрузка по WiFi через IPv4 NAT упирается в 30–40 Мбит/с, при этом upload, IPv6 и проводная сеть работают нормально ([openwrt/mt76#1043](https://github.com/openwrt/mt76/issues/1043)). | `patches/mt76/9990-…` |
| 2 | **Device tree: удалены 3 режима вентилятора** `cpu-active-high`, `cpu-active-low`, `cpu-passive` | Первая ступень в `mt7987.dtsi` включается с **40 °C** на PWM 128/255 — вентилятор громко крутится практически всегда. | `scripts/fit-dtb-patch.py` + workflow |
| 3 | **luci-app-h5000m-fancontrol** в образе | Управление вентилятором по кривой (silent / balanced / performance / custom) с гистерезисом и задержкой сброса оборотов. | собирается в SDK |
| 4 | **EEE off на порту `eth0` (RTL8221B)** — на H5000M это LAN, на Beryl 7 — WAN | Патч `720-04-net-phy-realtek-setup-aldps` в 25.12 пишет `PHYCR1` в `MDIO_MMD_VEND1` вместо `VEND2`; на линках 1G/100M порт сильно тормозит. В main исправлено коммитом [5652b98952](https://github.com/openwrt/openwrt/commit/5652b98952c4da76060bbe051b521da3dba7164f), в 25.12 не перенесено. | `files/etc/hotplug.d/iface/99-rtl8221b-eee-off` + `ethtool` |
| 5 | **WiFi-регион по умолчанию** (параметр `wifi_country`, по умолчанию `RU`) | Для обоих устройств регион в `board.json` не задан, радио получают `00`. hostapd отказывается работать на большинстве каналов 5 ГГц («Region unspecified»), а так как 2.4 и 5 ГГц висят на одном `phy0`, падают **обе** сети. | `files/etc/board.d/99-wifi-defaults`, `files/etc/uci-defaults/90-wifi-country` |
| 6 | **WiFi включён сразу после установки**: SSID `OpenWrt` на 2.4 и 5 ГГц, **без пароля** | В ванильной OpenWrt WiFi после установки выключен — без кабеля к роутеру не подключиться. | `files/etc/board.d/99-wifi-defaults` |
| 7 | **mt7996 ожидает завершения init_work при выгрузке** | При снятии устройства отложенная инициализация могла продолжиться во время освобождения ресурсов. | [upstream 2e0293605f69](https://github.com/openwrt/mt76/commit/2e0293605f69), патч 9991 |
| 8 | **mt7996 проверяет длину сообщений журнала firmware** | Драйвер проверяет границы заголовка RX, TLV и данных перед передачей строки в журнал или чтением сигнатуры. | [upstream d605c024dbb7](https://github.com/openwrt/mt76/commit/d605c024dbb7), патч 9992 |
| 9 | **hostapd координирует запуск радио на одном wiphy** | При смене канала, ACS и HT scan запуск соседней точки доступа откладывается с проверкой каждые 100 мс, до 30 секунд. В 25.12.7 изменение радиоконфигурации уже вызывает полный перезапуск. | [upstream 9f0bbefb](https://github.com/openwrt/openwrt/commit/9f0bbefb), каталог `patches/hostapd` |

Дополнительно в образ ставятся `luci` и `ethtool`. Всё остальное — как в официальном
профиле выбранного устройства.

---

## Как это устроено

### Ядро и device tree

ImageBuilder не пересобирает FIT-образ ядра, а берёт готовый `<профиль>-kernel.bin`.
Скрипт `scripts/fit-dtb-patch.py` (на `libfdt`) правит именно его:

1. проверяет, что FIT не подписан и все хэши исходного образа верны;
2. находит единственный sub-image `flat_dt`, удаляет в нём заданные узлы;
3. проверяет, что обязательные узлы остались (`cpu-active-hot`, `trips/crit`);
4. пересчитывает хэши (`crc32`, `sha1`/`sha256`) только у DTB;
5. убеждается, что все остальные sub-images (ядро) не изменились, иначе падает.

Удаляется ровно то же, что и в DTS-патче автора fancontrol:

```dts
&{/thermal-zones/cpu-thermal/cooling-maps} {
	/delete-node/ cpu-active-high;
	/delete-node/ cpu-active-low;
	/delete-node/ cpu-passive;
};
```

Троттлинг CPU (`cpu-active-hot`, 117 °C), trip `hot` (120 °C) и аварийное отключение
(`critical`, 125 °C) остаются в ядре.

### mt76

mt76 собирается в официальном SDK того же релиза: к штатным патчам OpenWrt добавляются
патчи 9990–9992, `PKG_RELEASE` увеличивается на 101 (в 25.12.7 с `r4` до `r105`), чтобы пропатченные
пакеты считались новее официальных. В образ попадают `kmod-mt76-core`, `kmod-mt76-connac`,
`kmod-mt7996e`.

Суть патча:

```c
/* было */
if (!is_8023 || pid >= MT_PACKET_ID_FIRST)
	mt7996_mac_write_txwi(...);
...
if (!is_8023 || pid >= MT_PACKET_ID_FIRST)
	txp->fw.flags |= cpu_to_le16(MT_CT_INFO_APPLY_TXD);

/* стало: всегда */
mt7996_mac_write_txwi(...);
...
txp->fw.flags |= cpu_to_le16(MT_CT_INFO_APPLY_TXD);
```

Патч совпадает с вариантом из mt76#1043 (адаптирован под сигнатуру с `link_id` в 25.12.6)
и с тем, что используют другие сборки для H5000M. MT7990 (Beryl 7) обслуживается тем же
`mt7996e` и тем же путём TX, поэтому патч действует и на нём.

### EEE на RTL8221B

Драйвер Realtek PHY в filogic встроен в ядро (`CONFIG_REALTEK_PHY=y`), поэтому исправить
его без пересборки ядра нельзя. Вместо этого hotplug-скрипт на `ifup` выключает EEE на
`eth0` через `ethtool`, только если плата `hiveton,h5000m` или `glinet,gl-mt3600be` и EEE
сейчас включён. Факт отключения пишется в лог (`logread | grep rtl8221b-eee`).

### WiFi-регион

Работает в двух местах, чтобы покрыть оба сценария:

- **Чистая установка или сброс** — `board.d`-скрипт добавляет страну в `board.json` через
  штатный `ucidef_set_country`. При генерации конфига (`wifi config`) OpenWrt сам
  прописывает её во все радио. Так же OpenWrt делает это для других устройств.
- **Обновление с сохранением настроек** — `uci-defaults`-скрипт один раз после прошивки
  ставит страну только тем радио, где она пустая или `00`. Явно выбранную страну не трогает.

Код страны подставляется в оба скрипта при сборке (плейсхолдер `@COUNTRY@`).

### WiFi по умолчанию

Тот же `board.d`-скрипт вызывает `ucidef_set_wireless all "OpenWrt" none`. При генерации
конфига OpenWrt создаёт на обоих диапазонах открытую точку `OpenWrt` и включает её
(`disabled='0'`). Срабатывает только при генерации `board.json` — на первой загрузке
после прошивки без сохранения настроек или после сброса. При sysupgrade с сохранением
настроек существующий конфиг WiFi не меняется.

> ⚠️ Сразу после первой загрузки сеть открыта, а у root нет пароля — любой рядом может
> зайти в LuCI. Первым делом задайте пароль root и пароль WiFi.

---

## Сборка

### Самостоятельная сборка в своём форке

1. Войдите в GitHub, откройте [p0sixxx/mt7987-openwrt](https://github.com/p0sixxx/mt7987-openwrt) и нажмите **Fork → Create fork**. Для сборки достаточно копии под вашим аккаунтом.
2. В своём форке откройте вкладку **Actions**. Если GitHub предложит включить workflows, подтвердите. Выберите **MT7987 firmware (H5000M / Beryl 7, official kernel + tweaks)** и нажмите **Run workflow**.
3. Оставьте ветку `main` и выберите модель в поле `device`. Для Beryl 7 укажите `glinet_gl-mt3600be`, для H5000M — `hiveton_h5000m`. Один запуск собирает образ для одного устройства.
4. В поле `extra_packages` перечислите нужные пакеты через пробел. Например, `luci-i18n-base-ru kmod-usb-net-qmi-wwan` добавит русский перевод LuCI и драйвер QMI-модемов. При необходимости выберите страну в `wifi_country`, затем подтвердите запуск кнопкой **Run workflow**.
5. Откройте запущенную сборку во вкладке **Actions**. После успешного завершения скачайте ZIP из раздела **Artifacts** внизу страницы. При параметрах по умолчанию архив называется `h5000m-25.12.7-p0six` или `beryl7-25.12.7-p0six`. Распакуйте его и сверьте SHA-256 файла `*-squashfs-sysupgrade.bin` с `sha256sums.txt`. Список пакетов вашего образа находится в файле `.manifest`.

Чтобы собрать следующую версию с изменениями из основного репозитория, откройте **Sync fork → Update branch** в своём форке и повторите запуск с нужным списком пакетов.

### Параметры сборки

| Параметр | По умолчанию | Описание |
| --- | --- | --- |
| `device` | `hiveton_h5000m - Hiveton/AirPi H5000M` | Устройство: H5000M или `glinet_gl-mt3600be - GL.iNet Beryl 7 (GL-MT3600BE)`. |
| `version` | `25.12.7` | Релиз OpenWrt. Должен содержать профиль выбранного устройства (оба есть в 25.12.7). |
| `fancontrol_ref` | `v2.1.0` | Тег или ветка [luci-app-h5000m-fancontrol](https://github.com/FAN789/luci-app-h5000m-fancontrol). Приложение не привязано к плате (ищет `pwmfan` и термозону CPU), на Beryl 7 работает так же. |
| `image_name` | `p0six` | Метка в имени файла прошивки: `openwrt-<version>-<image_name>-…`. Буквы, цифры, точка, дефис. |
| `wifi_country` | `RU - Russian Federation` | WiFi-регион по умолчанию. Выпадающий список всех стран — тот же, что в LuCI (из `iwinfo`). В образ записывается только двухбуквенный код. |
| `extra_packages` | — | Дополнительные пакеты в образ через пробел, например `luci-i18n-base-ru kmod-usb-net-qmi-wwan`. |

Этапы:

1. Скачиваются официальные **SDK**, **ImageBuilder** и **sysupgrade** выбранного профиля,
   sha256 каждого сверяется с `sha256sums` релиза.
2. В SDK обновляются фиды, к mt76 добавляется патч, клонируется fancontrol, собираются
   mt76 и fancontrol.
3. В ImageBuilder патчится DTB внутри FIT ядра, локальные apk кладутся в `packages/`.
4. `make image` с `FILES=files/` и списком пакетов.
5. Проверка образа (см. ниже) и выгрузка артефактов.

Сборка занимает около 1–1,5 часа. Логи сборки пакетов сохраняются отдельным артефактом
`build-logs-<устройство>-<version>` даже при ошибке.

---

## Что проверяет CI

Сборка падает, если не выполнено хотя бы одно условие:

- журнал компиляции mt76 подтверждает применение патчей 9990, 9991 и 9992;
- собраны ровно 7 пакетов: `kmod-mt76-core`, `kmod-mt76-connac`, `kmod-mt7996e`,
  `luci-app-h5000m-fancontrol`, `luci-i18n-h5000m-fancontrol-ru`, `hostapd-common` и `wpad-basic-mbedtls`;
- в manifest образа `kmod-mt7996e` с пропатченным release (`-r105`), обе сборки hostapd имеют ревизию r111, есть fancontrol и `ethtool`;
- **sha256 ядра в нашем образе равен sha256 ядра в официальном sysupgrade;**
- в DTB нашего образа нет `cpu-active-high/low`, `cpu-passive`, но есть `cpu-active-hot`;
- в rootfs лежит EEE-скрипт;
- в rootfs лежат оба скрипта WiFi-региона с нужной страной и настройка WiFi по умолчанию.

Пример успешного вывода шага **Verify image**:

```
--- official image:
kernel-1: sha256=cad571722df9e0cd…
fdt-1: sha256=3d9fd9d190fc8c9e…  (device tree)
/thermal-zones/cpu-thermal/cooling-maps/cpu-active-high: present
--- our image:
kernel-1: sha256=cad571722df9e0cd…
fdt-1: sha256=a38070b2c577dbc7…  (device tree)
/thermal-zones/cpu-thermal/cooling-maps/cpu-active-high: absent
...
OK: kernel identical to official 25.12.6 (same vermagic)
```

---

## Артефакты

Артефакт `h5000m-<version>-<image_name>` или `beryl7-<version>-<image_name>` на странице
запуска (блок **Artifacts**):

| Файл | Назначение |
| --- | --- |
| `openwrt-<ver>-<name>-mediatek-filogic-<профиль>-squashfs-sysupgrade.bin` | Прошивка, для U-Boot и sysupgrade |
| `openwrt-<ver>-<name>-mediatek-filogic-<профиль>.manifest` | Список пакетов в образе |
| `kmod-mt76-core-…-r105.apk`, `kmod-mt76-connac-…-r105.apk`, `kmod-mt7996e-…-r105.apk` | Фикс WiFi отдельно |
| `hostapd-common-…apk`, `wpad-basic-mbedtls-…apk` | Согласованные версии hostapd для обоих радио |
| `luci-app-h5000m-fancontrol-…apk` | Управление вентилятором отдельно |
| `sha256sums.txt` | Контрольные суммы (`sha256sum -c sha256sums.txt`) |

GitHub отдаёт артефакт zip-архивом, прошивать нужно распакованный `.bin`.
Артефакты хранятся 90 дней.

---

## Первая прошивка со стоковой HigoOS (H5000M)

> ⚠️ **Никогда не прошивайте BL2 / FIP / GPT** и не трогайте раздел `factory`.
> BL2 у модифицированных плат (2/4 ГБ RAM) настроен продавцом под установленную память.
> Пока BL2 и FIP целы, U-Boot failsafe доступен всегда и любую ошибку можно перепрошить.

### 1. Бэкап (на стоке, по SSH, обычно `192.168.88.1`)

```sh
# список разделов eMMC с размерами и именами — сохраните вывод
for p in /sys/class/block/mmcblk0*; do
  n=$(basename $p); s=$(cat $p/size); l=$(grep PARTNAME $p/uevent | cut -d= -f2)
  echo "$n  $((s/2048)) MiB  $l"
done

# GPT и все мелкие разделы (BL2 в mmcblk0boot0, FIP, factory, env, …)
mkdir -p /tmp/bk && cd /tmp/bk
dd if=/dev/mmcblk0 of=gpt-primary.bin bs=512 count=34
S=$(cat /sys/class/block/mmcblk0/size)
dd if=/dev/mmcblk0 of=gpt-backup.bin bs=512 skip=$((S-33)) count=33
for p in /sys/class/block/mmcblk0boot* /sys/class/block/mmcblk0p*; do
  n=$(basename $p); s=$(cat $p/size); l=$(grep PARTNAME $p/uevent | cut -d= -f2)
  [ "$s" -le 131072 ] && dd if=/dev/$n of="$n${l:+-$l}.img" bs=1M 2>/dev/null && echo "saved $n $l"
done
sha256sum * > SHA256SUMS
```

Забрать на ПК: `scp -O -r root@192.168.88.1:/tmp/bk ./h5000m-backup`.
Стоковые `kernel` и `rootfs` снимите потоком (номера разделов — из списка выше):

```sh
ssh root@192.168.88.1 "dd if=/dev/mmcblk0pK bs=1M" > stock-kernel.img
ssh root@192.168.88.1 "dd if=/dev/mmcblk0pR bs=1M | gzip -1" > stock-rootfs.img.gz
```

На Windows не перенаправляйте бинарный вывод через `>` в Windows PowerShell 5 — он портит
данные. Используйте `cmd.exe`, WSL или `scp`.

### 2. Раздел `factory`

```sh
F=/dev/$(for p in /sys/class/block/mmcblk0p*; do grep -q 'PARTNAME=factory' $p/uevent && basename $p; done)
hexdump -C $F | head -5
```

- Одни `00`/`ff` — нормально, ничего не делать.
- Если там EEPROM вендора (после бэкапа) — обнулить первые 7680 байт, с ним WiFi на mt76
  работает хуже: `dd if=/dev/zero of=$F bs=512 count=15 conv=fsync; sync`.

### 3. U-Boot failsafe

1. Выключить питание, подключить ПК к **LAN**-порту (`eth0`, дальний от разъёма питания).
2. Зажать **Reset**, включить питание, держать 5–10 секунд.
3. Сетевая карта ПК на **DHCP**: если пришёл адрес 192.168.9.x — открыть
   **http://192.168.9.1**. Если адреса нет — статический 192.168.1.100/24 и
   **http://192.168.1.1** (встречаются оба варианта загрузчика).
4. *(Необязательно)* загрузить в память официальный
   `openwrt-<ver>-mediatek-filogic-hiveton_h5000m-initramfs-kernel.bin`, если на странице
   есть такой пункт. Ничего не пишет во flash — удобно проверить RAM, сеть и WiFi.
5. Пункт **Firmware** → `…-squashfs-sysupgrade.bin`. Загрузчик принимает именно sysupgrade-
   архив (CONTROL + kernel + root) и сам пишет разделы `kernel` и `rootfs`.
6. Ждать 2–3 минуты, питание не отключать.

Пункты `factory`, BL2, FIP, GPT на странице не трогать.

**Альтернатива:** со стока `sysupgrade -n -v /tmp/openwrt-…-sysupgrade.bin`. Если sysupgrade
ругается на имя платы — не форсировать `-F`, а прошить через U-Boot.

---

## Первая прошивка со стоковой GL.iNet (Beryl 7)

> ⚠️ Раздел **`Factory`** на Beryl 7 содержит **заводскую калибровку WiFi** (EEPROM MT7990)
> и MAC-адреса — его **не стирать и не перезаписывать**. BL2 / FIP тоже не трогать.

### 1. Бэкап (на стоке, по SSH, обычно `192.168.8.1`, пароль — от веб-панели)

```sh
cat /proc/mtd                       # сохраните вывод
mkdir -p /tmp/bk && cd /tmp/bk
for m in $(sed -n 's/^\(mtd[0-9]*\):.*"\(.*\)"/\1:\2/p' /proc/mtd); do
  n=${m%%:*}; l=${m#*:}
  [ "$l" = ubi ] && continue        # ubi (~470 МБ) не влезет в RAM, не нужен
  dd if=/dev/$n of="$n-$l.bin" 2>/dev/null && echo "saved $n $l"
done
sha256sum * > SHA256SUMS
```

Забрать на ПК: `scp -O -r root@192.168.8.1:/tmp/bk ./beryl7-backup`. Главное в бэкапе —
`Factory`: без него калибровку WiFi не восстановить.

### 2. U-Boot failsafe

1. Выключить питание, подключить ПК к любому порту.
2. Зажать **Reset**, включить питание, держать ~5 секунд (LED мигает и затем горит).
3. На ПК статический адрес **192.168.1.10/24**, шлюз 192.168.1.1, открыть **http://192.168.1.1**.
4. Загрузить `…-glinet_gl-mt3600be-squashfs-sysupgrade.bin`, подтвердить, ждать 2–3 минуты.

Альтернатива — со стока через SSH: `sysupgrade -n -v /tmp/openwrt-…-sysupgrade.bin`. Если
стоковая прошивка не принимает образ (проверка имени платы/метаданных) — не форсировать
`-F`, а прошить через U-Boot. Вернуться на сток можно через тот же U-Boot (прошивка GL.iNet
для MT3600BE с сайта GL).

---

## Обновление

С уже установленной сборки — обычный sysupgrade из LuCI или
`sysupgrade -v /tmp/openwrt-…-sysupgrade.bin`. Имя платы совпадает с официальным, U-Boot
больше не нужен. Настройки сохраняются; WiFi-регион выставится, только если он был пустой
или `00`.

На официальный образ можно вернуться тем же sysupgrade.

---

## Установка только apk на официальную прошивку

Для тех, кто хочет остаться на **официальной** прошивке **той же версии** и поставить
только фикс WiFi и/или fancontrol. На другой версии модули не загрузятся (другой vermagic).

```sh
scp -O kmod-*.apk luci-app-h5000m-fancontrol-*.apk root@192.168.1.1:/tmp/
ssh root@192.168.1.1
apk add --allow-untrusted /tmp/kmod-mt76-core-*.apk /tmp/kmod-mt76-connac-*.apk /tmp/kmod-mt7996e-*.apk
apk add --allow-untrusted /tmp/luci-app-h5000m-fancontrol-*.apk   # по желанию
reboot
```

- `--allow-untrusted` нужен, потому что пакеты подписаны ключом сборки, а не ключом OpenWrt.
- Без DTS-патча ядро продолжит само поднимать обороты вентилятора, и фактические обороты
  могут быть выше выставленных в fancontrol. Полный эффект — только с прошивкой.
- EEE-фикс и WiFi-регион в apk не входят — их можно сделать вручную
  (`ethtool --set-eee eth0 eee off`, страна в Network → Wireless).
- После sysupgrade на новый релиз пакеты заменятся официальными.

---

## Проверка после прошивки

По умолчанию: `192.168.1.1`, root без пароля, **WiFi включён**: открытая точка `OpenWrt`
на 2.4 и 5 ГГц. При sysupgrade с сохранением настроек остаётся ваш конфиг WiFi.

```sh
cat /etc/openwrt_release | grep DESCRIPTION
free -m                                        # объём RAM
apk info -v | grep -E 'mt7996e|mt76-core'      # -r105 = пропатченный mt76
apk update && apk add kmod-tcp-bbr             # официальные kmod ставятся → vermagic родной
/etc/init.d/h5000m-fancontrol status           # running
cat /sys/class/thermal/thermal_zone0/temp      # температура CPU, м°C
ethtool --show-eee eth0                        # EEE disabled
logread | grep rtl8221b-eee
uci show wireless | grep country               # нужный регион на всех радио
iw reg get
dmesg | grep -iE 'mt7996|eeprom' | head
```

Сразу после прошивки:

1. задать пароль root;
2. задать пароль WiFi (Network → Wireless → Edit → Wireless Security), при желании сменить SSID;
3. выбрать профиль вентилятора — по умолчанию `balanced`, для тишины `silent`;
4. *(по желанию)* Network → Firewall → включить software и hardware flow offloading —
   в ванильной сборке оба выключены, а PPE на MT7987 работает.

Скорость WiFi через NAT проверять с клиента: `iperf3 -4 -R -c <сервер>`. Именно IPv4
download был затронут багом; IPv6 может «маскировать» проблему.

---

## Нюансы и известные особенности

Общие:

- **Оба WiFi-диапазона на одном `phy0`** (режим multi-radio). Один hostapd
  обслуживает обе точки: если конфиг одного диапазона невалиден (неразрешённый канал,
  ширина, DFS без региона), падают **обе** сети. Смотрите `logread | grep hostapd`.
- **DFS-каналы** (52–144) требуют проверки на радары (CAC) до 10 минут перед стартом.
- **5 ГГц ограничен 5170–5835 МГц** в DTS (`ieee80211-freq-limit`); 6 ГГц нет.
- **Вентилятор при загрузке** крутится на полных оборотах, пока не стартует fancontrol
  (несколько десятков секунд), — ядро больше им не управляет.
- В LuCI приложение вентилятора называется «H5000M fan control» (System → …) и на Beryl 7 —
  это просто название пакета.

H5000M:

- **`eeprom load fail, use default bin`** в `dmesg` — на этой плате это нормально: раздел
  `factory` пустой, драйвер берёт штатный EEPROM OpenWrt.
- **Объём RAM** определяет BL2, а не прошивка: в DTS нет узла `/memory`, размер передаёт
  загрузчик. Сборка одинакова для 1/2/4 ГБ.
- **Порты:** `eth0` (RTL8221B, дальний от питания) — LAN, `eth1` (встроенный 2.5G PHY) — WAN.
- **MAC-адреса** генерируются из CID eMMC (как в стоке): LAN, WAN = LAN+1, phy = LAN+2/+3.
- **Антенны:** 7 разъёмов SMA — 3 для WiFi (двухдиапазонные 2.4/5 ГГц) и 4 для модема.
  Для WiFi нужны антенны с **SMA-male** (штырёк внутри), не RP-SMA.
- **5G-модем** в образ не добавлен: пакеты под конкретный модуль ставятся через `apk`
  или `extra_packages` при сборке.

Beryl 7:

- **Порты:** `eth0` (RTL8221B) — **WAN**, `eth1` (встроенный 2.5G PHY) — LAN. EEE
  отключается на WAN.
- **EEPROM WiFi и MAC** берутся из раздела `Factory` (заводская калибровка), в `dmesg`
  ошибки загрузки EEPROM быть не должно.
- **Переключатель Mode** — это `BTN_0` (EV_SW); по умолчанию ни к чему не привязан.
- **USB 3.0** — питание порта управляется GPIO и включено по умолчанию; для модема/накопителя
  нужные `kmod-usb-*` добавить через `extra_packages` или `apk`.
- **RAM 512 МБ** — для тяжёлых пакетов (sing-box, AdGuard Home и т.п.) хватает, но без запаса.

---

## Структура репозитория

```
.github/workflows/firmware.yml                  сборка (выбор устройства), проверки, артефакты
patches/mt76/9990-…-always-fill-txwi-…patch     патч mt76
scripts/fit-dtb-patch.py                        правка DTB внутри FIT (libfdt)
files/                                          файлы, добавляемые в rootfs (FILES= ImageBuilder)
  etc/hotplug.d/iface/99-rtl8221b-eee-off       EEE off на eth0 (RTL8221B)
  etc/board.d/99-wifi-defaults                  регион + WiFi включён, SSID OpenWrt (новый конфиг)
  etc/uci-defaults/90-wifi-country              регион для радио без страны (после обновления)
```

`fit-dtb-patch.py` можно использовать отдельно:

```sh
python3 scripts/fit-dtb-patch.py info  kernel.bin --check /thermal-zones/cpu-thermal/cooling-maps/cpu-passive
python3 scripts/fit-dtb-patch.py patch kernel.bin out.bin --delete /path/node [--delete …] [--require /path/node]
```

---

## Когда правки можно убрать

| Правка | Убрать, когда |
| --- | --- |
| mt76 TXWI | фикс из mt76#1043 попадёт в mt76, который использует релиз 25.12.x |
| EEE off | в 25.12 перенесут исправление ALDPS (5652b98952) |
| WiFi-регион | можно оставить: просто задаёт регион по умолчанию |
| WiFi по умолчанию | по вкусу: удалить строку `ucidef_set_wireless` в `board.d`-скрипте |
| DTS вентилятора | оставить, пока используется fancontrol |

При выходе нового 25.12.x достаточно запустить workflow с новой версией — проверки CI
покажут, если что-то в официальном образе изменилось.

---

## Благодарности

- [fildunsky](https://github.com/openwrt/openwrt/pull/21398) — поддержка H5000M в OpenWrt
- [Tianling Shen](https://github.com/openwrt/openwrt/pull/22476) — поддержка GL-MT3600BE в OpenWrt
- участники [openwrt/mt76#1043](https://github.com/openwrt/mt76/issues/1043) — патч TXWI
- [FAN789](https://github.com/FAN789/luci-app-h5000m-fancontrol) — luci-app-h5000m-fancontrol и DTS-патч
- a43 (4PDA) — обход EEE для LAN на RTL8221B
- [Daniel Golle](https://github.com/dangowrt) — исправление ALDPS в main ([5652b98952](https://github.com/openwrt/openwrt/commit/5652b98952c4da76060bbe051b521da3dba7164f))

---

Неофициальная сборка, не связанная с проектом OpenWrt. Используете на свой риск.
