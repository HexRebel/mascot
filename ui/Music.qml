// Music.qml - whether music plays, from MPRIS (Spotify, cmus, mpv...), for the
// owl on its branch (MusicOnWall). Only music: a browser and anything from
// YouTube are left out, so a video does not count. Its own file, loaded by
// shell.qml: a Quickshell without Quickshell.Services.Mpris fails only here,
// and the bubble goes on without it.

import QtQuick
import Quickshell.Services.Mpris

QtObject {
    readonly property var browsers: ["firefox", "chromium", "chrome", "brave", "qutebrowser"]

    function isMusic(player: MprisPlayer): bool {
        const id = (player.identity ?? "").toLowerCase();
        const dbus = (player.dbusName ?? "").toLowerCase();
        const title = (player.trackTitle ?? "").toLowerCase();
        const artist = (player.trackArtist ?? "").toLowerCase();
        if (browsers.some(name => id.includes(name) || dbus.includes(name)))
            return false;
        return ![id, title, artist].some(text => text.includes("youtube"));
    }

    readonly property bool playing: Mpris.players.values.some(p => p.isPlaying && isMusic(p))
}
