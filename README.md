<p align="center"><img src="assets/banner.svg" alt="Kalender" width="700"></p>

<p align="center">
  <a href="https://github.com/Lucas-hier/kalender/releases/latest"><img src="https://img.shields.io/github/v/release/Lucas-hier/kalender?style=for-the-badge&label=Download&color=2997FF&labelColor=070D1F" alt="Neueste Version herunterladen"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/HTML-0F27A0?style=flat-square&labelColor=070D1F" alt="HTML">
  <img src="https://img.shields.io/badge/JavaScript-0F27A0?style=flat-square&labelColor=070D1F" alt="JavaScript">
  <img src="https://img.shields.io/badge/Python-0F27A0?style=flat-square&labelColor=070D1F" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-0F27A0?style=flat-square&labelColor=070D1F" alt="SQLite">
</p>

<p align="center"><img src="assets/screenshot.png" alt="Monatsansicht mit Terminen" width="800"></p>

Lokaler Kalender mit Notizen, Einkaufsliste und To-do. Keine Abhängigkeiten.

## Ohne Server

`kalender.html` im Browser öffnen. Daten bleiben im Browser.

## Mit Server (Benutzer, Login, Admin)

Braucht Python 3.

```sh
python3 kalender-server.py add NAME   # Benutzer anlegen
python3 kalender-server.py            # http://127.0.0.1:1414
python3 kalender-server.py 0.0.0.0    # im Netzwerk erreichbar
```

Der erste angelegte Benutzer ist automatisch Admin.

Admin-Seite: `/admin`.

## Sicherheit

Der Server spricht nur HTTP. Nur im Heimnetz, über VPN oder hinter einem HTTPS-Proxy betreiben.

## Datenschutz

Keine Telemetrie, keine externen Dienste. Alle Daten bleiben im Browser oder in `kalender.db` auf deinem Server. Wer den Server für andere betreibt, ist selbst für den Datenschutz (z. B. DSGVO) verantwortlich. Der Admin kann Konten ändern und löschen, die Daten in `kalender.db` sind nicht verschlüsselt.

## Lizenz

Kostenlos benutzen und für den eigenen Gebrauch ändern: erlaubt. Hochladen, weitergeben oder verkaufen: nicht erlaubt, auch nicht geändert. Details in [LICENSE](LICENSE).

Das Wasserzeichen **Lucas_hier** mit dem Link zum Repo muss drin und sichtbar bleiben, auch wenn du etwas änderst.
