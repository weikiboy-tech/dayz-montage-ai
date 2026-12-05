# DayZ Montage AI

Freebuff-Skill für eigene DayZ-Kills und gemeinsame Kämpfe aus lokalen Medal-Clips. Freebuff sichtet die Bildfolgen und beurteilt die Beteiligung des Kameraspielers. Die Python-Skripte bereiten das Material auf, schneiden die ausgewählten Szenen mit FFmpeg und vergleichen die exportierten Höhepunkte mit ihren Quellen.

## Installation

1. Installiere Python 3, NumPy (`python -m pip install numpy`) und FFmpeg mit ffprobe. Der mitgelieferte Cutter verwendet die Windows-Schriften Arial und Arial Bold.
2. Lade die Datei [freebuff-cutting.zip](freebuff-cutting.zip) herunter. Öffne in Freebuff **Settings → Skills → Upload** und aktiviere den Skill.
3. Starte einen lokalen Freebuff-Chat und gib deinen Clip-Ordner an.

> Schneide mit freebuff-cutting meine DayZ-Clips aus diesem Ordner. Nimm meine Kills und gemeinsame Kämpfe auf, bei denen ich sichtbar beteiligt bin.

Der Standardschnitt verwendet Originalton und 720p60. Freebuff kann bei der Sichtung je nach Modell Bilder an seinen Cloud-Dienst übertragen. Die [Skill-Anleitung](freebuff-cutting/SKILL.md) beschreibt die Gegenprobe bei Teammate-Kills und die Kontrolle des fertigen Films.

[Beispielmontage mit Kapiteln](https://weikiboy-tech.github.io/dayz-montage-review/)
