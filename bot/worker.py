#    This file is part of the CompressorQueue distribution.
#    Copyright (c) 2021 Danish_00
#    Script Improved by Anshusharma

from .FastTelethon import download_file, upload_file
from .funcn import *
from .config import *
import asyncio
from datetime import datetime as dt
import time
from pathlib import Path
import os

# ===================== QUALITY SETTINGS =====================
QUALITY_OPTIONS = {
    "1080": "1920:-1",
    "720": "1280:-1",
    "540": "960:-1",
    "360": "640:-1",
}

# ==================== QUALITY SELECTOR ====================
async def quality_selector(event):
    if not event.media or not hasattr(event.media, "document"):
        return
    
    if str(event.sender_id) not in OWNER and event.sender_id != DEV:
        return await event.reply("**Sorry! You are not authorised.**")
    
    markup = []
    for name in QUALITY_OPTIONS.keys():
        markup.append([Button.inline(f"{name}p", data=f"qual_{name}_{event.id}")])
    
    markup.append([Button.inline("❌ Cancel", data="cancel_qual")])
    
    await event.reply(
        "**🎥 Video Received!**\n\n**Select Compression Quality:**",
        buttons=markup
    )


# ==================== CALLBACK FOR QUALITY ====================
@client.on(events.CallbackQuery(pattern=r"qual_(\d+)_(\d+)"))
async def quality_callback(e):
    try:
        quality, msg_id = e.pattern_match.groups()
        quality = str(quality)
        
        original_msg = await e.client.get_messages(e.chat_id, int(msg_id))
        if not original_msg or not original_msg.media:
            return await e.answer("Message not found!", alert=True)
        
        await e.edit(f"**✅ Selected: {quality}p**\n\n**Downloading...**")
        
        if WORKING or len(QUEUE) > 0:
            QUEUE.update({original_msg.id: [quality, original_msg]})
            return await e.edit("**Added to Queue**")
        
        WORKING.append(1)
        await start_compression(e, original_msg, quality)
        
    except Exception as er:
        LOGS.info(er)
        WORKING.clear()


@client.on(events.CallbackQuery(pattern="cancel_qual"))
async def cancel_qual(e):
    await e.edit("**Process Cancelled**")
    await asyncio.sleep(2)
    await e.delete()


# ==================== MAIN COMPRESSION FUNCTION ====================
async def start_compression(event, msg, quality):
    try:
        s = dt.now()
        ttt = time.time()
        xxx = await event.edit("**⬇️ Downloading...**")
        
        dir = "downloads/"
        file = msg.media.document
        filename = msg.file.name
        if not filename:
            filename = f"video_{dt.now().isoformat('_', 'seconds')}.mp4"
        
        dl = dir + filename
        
        # Download
        with open(dl, "wb") as f:
            await download_file(
                client=msg.client,
                location=file,
                out=f,
                progress_callback=lambda d, t: asyncio.get_event_loop().create_task(
                    progress(d, t, xxx, ttt, f"**⬇️ Downloading**\n__{filename}__")
                ),
            )
        
        es = dt.now()
        newFile = dl.replace("downloads/", "").replace("_", " ")
        
        # Output path
        rr = "encode"
        bb = Path(dl).stem + f"_{quality}p.mkv"
        out = f"{rr}/{bb}"
        
        thum = "thumb.jpg"
        dtime = ts(int((es - s).seconds) * 1000)
        
        # Scale filter
        scale = QUALITY_OPTIONS.get(quality, "1280:-1")
        
        hehe = f"{out};{dl};0"
        wah = code(hehe)
        
        nn = await xxx.edit(
            f"**🗜 Compressing to {quality}p...**",
            buttons=[
                [Button.inline("📊 STATS", data=f"stats{wah}")],
                [Button.inline("❌ CANCEL", data=f"skip{wah}")]
            ],
        )
        
        # ==================== FFmpeg Command ====================
        cmd = f'''ffmpeg -i "{dl}" -vf scale={scale}:flags=lanczos \
-c:v libx264 -crf 23 -preset medium \
-c:a aac -b:a 128k -movflags +faststart \
"{out}" -y'''
        
        process = await asyncio.create_subprocess_shell(
            cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        er = stderr.decode()
        if er and "Error" in er:
            await nn.edit(f"**FFmpeg Error:** {er[:500]}")
            WORKING.clear()
            os.remove(dl)
            if os.path.exists(out):
                os.remove(out)
            return
        
        # ==================== UPLOAD ====================
        ees = dt.now()
        ttt = time.time()
        await nn.delete()
        
        nnn = await xxx.client.send_message(xxx.chat_id, "**⬆️ Uploading...**")
        
        with open(out, "rb") as f:
            ok = await upload_file(
                client=xxx.client,
                file=f,
                name=out,
                progress_callback=lambda d, t: asyncio.get_event_loop().create_task(
                    progress(d, t, nnn, ttt, f"**⬆️ Uploading**\n__{bb}__")
                ),
            )
        
        await nnn.delete()
        
        # Stats
        org = int(Path(dl).stat().st_size)
        com = int(Path(out).stat().st_size)
        pe = 100 - ((com / org) * 100)
        per = f"{pe:.2f}%"
        
        eees = dt.now()
        x = dtime
        xx = ts(int((ees - es).seconds) * 1000)
        xxx_time = ts(int((eees - ees).seconds) * 1000)
        
        a1 = await info(dl, xxx)
        a2 = await info(out, xxx)
        
        dk = f"""<b>File Name:</b> {newFile}
        
<b>Original Size:</b> {hbs(org)}
<b>Compressed Size:</b> {hbs(com)}
<b>Compression:</b> {per}

<b>Quality:</b> {quality}p
<b>Get Mediainfo:</b> <a href='{a1}'>Before</a> / <a href='{a2}'>After</a>

<i>Downloaded in {x}
Encoded in {xx}
Uploaded in {xxx_time}</i>"""
        
        await e.client.send_file(
            e.chat_id,
            file=ok,
            force_document=True,
            caption=dk,
            thumb=thum,
            parse_mode="html"
        )
        
        # Cleanup
        os.remove(dl)
        os.remove(out)
        
    except Exception as er:
        LOGS.info(er)
        await xxx.edit("**Something went wrong!**")
    finally:
        WORKING.clear()


# ==================== OLD FUNCTIONS (Keep as it is) ====================
async def stats(e):
    try:
        wah = e.pattern_match.group(1).decode("UTF-8")
        wh = decode(wah)
        out, dl, id = wh.split(";")
        ot = hbs(int(Path(out).stat().st_size))
        ov = hbs(int(Path(dl).stat().st_size))
        processing_file_name = dl.replace("downloads/", "").replace("_", " ")
        ans = f"Processing Media:\n{processing_file_name}\n\nDownloaded:\n{ov}\n\nCompressed:\n{ot}"
        await e.answer(ans, cache_time=0, alert=True)
    except Exception as er:
        LOGS.info(er)
        await e.answer("Something Went Wrong.", cache_time=0, alert=True)


# Keep your old dl_link and encod function updated
async def encod(event):
    try:
        if not event.is_private:
            return
        if str(event.sender_id) not in OWNER and event.sender_id != DEV:
            return await event.reply("**Sorry You're not An Authorised User!**")
        if not event.media:
            return
        if hasattr(event.media, "document"):
            if not event.media.document.mime_type.startswith(("video", "application/octet-stream")):
                return
        else:
            return
        
        # Call quality selector instead of direct processing
        return await quality_selector(event)
        
    except BaseException as er:
        LOGS.info(er)
        WORKING.clear()


# Your old dl_link function remains same (optional)
