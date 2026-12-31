# 201. Export your Timeline

It takes about a minute, on your phone. Google no longer offers this file on a computer or in Google Takeout.

## iPhone

The drawings follow the English Google Maps app of December 2026.

![Five steps in Google Maps](../media/export-steps.jpg)

1. Open **Google Maps** and tap your picture at the top right
2. Tap **Your timeline**
3. Tap the **three dots** at the top
4. Tap **Location and privacy settings**
5. Tap **Export Timeline data**. Careful: *Delete all Timeline data* is right below it
6. Choose **Save to Files**. The file is called `location-history.json` or `Timeline.json`

## Android

Timeline is in the phone's settings, not in the Maps app.

1. Open **Settings**, then **Location**, then **Location services**, then **Timeline**
2. Tap **Export Timeline data** and choose where to save `Timeline.json`

The order differs a little between phone makers. The Android file looks different inside. The tool reads both kinds, but it **has not been tried with a real Android file yet**. If it fails, please open an issue, without attaching your file.

## Bring it to your computer

Use AirDrop, a cable or a USB stick. Avoid email, chat and shared folders: the file says where you live.

Leave it in the **Downloads** folder: Claude finds it there and copies it into the `my` folder of the project. Do not attach it to the chat, only say where it is: [why](../100-overview/102-privacy.md#what-claude-sees).

## If your Timeline is empty

| What you see | Why |
|---|---|
| No data at all | Timeline was off. Past days cannot be recovered. Turn it on now for next year |
| Some days missing | Location permission was "While using the app". Set it to "Always" |
| Nothing from your old phone | Timeline is kept on each phone. Export it on the old one, or restore its backup with the cloud button on the Timeline screen |
