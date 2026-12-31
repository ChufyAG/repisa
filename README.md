# icloud-folders

iCloud Drive and iCloud Photos as two folders on your Linux desktop. Drag files in
and they go to iCloud; what you save on the iPhone appears on its own.

*[En español](README.es.md)*

- **iCloud Drive** works both ways: copy, move, rename and delete.
- **iCloud Photos** is there to look at and copy from. It is read-only.
- **Your password is stored encrypted**, with its key in the keyring of your desktop.
- **It does not insist.** Too many sign-in tries can lock an Apple account, so it
  makes four an hour at most and tells you when a new code is needed.
- **Nothing gets lost quietly.** While iCloud is off its folder does not exist, and
  you cannot sign out while there are files still to be uploaded.

It is one Python file without dependencies. [rclone](https://rclone.org) does the
hard part, talking to Apple; this makes it a normal part of the desktop.

## Install

You need a desktop with systemd, and [rclone](https://rclone.org/install/) 1.74 or
newer. The one in your distribution may be older. On Ubuntu or Debian:

    sudo apt install fuse3 libsecret-tools libnotify-bin

Then:

    curl -LO https://raw.githubusercontent.com/ChufyAG/icloud-folders/main/icloud-folders
    python3 icloud-folders install

On the iPhone, turn on Settings > your name > iCloud > **Access iCloud Data on the
Web**. Then open **iCloud** in the applications menu, and type your Apple Account,
your password and the code. App-specific passwords do not work.

## Good to know

- Changes made on the iPhone take up to a minute to show. What you copy starts to
  upload after 3 seconds, and goes on after a restart.
- The session lasts about 30 days. Then a notice tells you, and it only asks for
  the code.
- Deleting here deletes in iCloud, which keeps it for 30 days in Recently Deleted.
  For that there is a small hidden file called `.Trash-1000` (or your user number)
  in iCloud Drive: leave it there.
- Up to 10 GB of what you open is kept on disk for each folder.
- In iCloud Photos, `PrimarySync` holds your library, with a folder for each album.
- Pages, Numbers and Keynote documents may fail to copy.
- To see HEIC photos on Ubuntu: `sudo apt install libheif-plugin-libde265`.
- iCloud Keychain is not included: Apple does not offer it on Linux.

## If something fails

| What you see | What to do |
| --- | --- |
| Not sure how it is | `icloud-folders status` |
| A folder does not appear | `journalctl --user -u icloud-folders@drive -n 30` (or `@photos`) |
| “please reauth” right after signing in | Known in rclone ([9966](https://github.com/rclone/rclone/issues/9966)). Open icloud.com, accept what it asks and sign in again |

Do not post the file `~/.config/icloud-folders/*.conf` or your Apple Account in an
issue.

## Remove

    icloud-folders uninstall

It closes the session and deletes the password, the local copies and the program.
Your files in iCloud stay.

## About the password

It is in `~/.config/icloud-folders`, encrypted, and the key that opens it is in the
keyring. As with the passwords of a browser, a program running as your user could
get to it. rclone does not send your password to Apple: it proves that it knows it
([how](https://rclone.org/iclouddrive/#authentication)).

## State of the project

New. It has been used with a real account on Ubuntu 26.04 with GNOME, in the version
this one comes from; other distributions and desktops have not been tried. The tests
need no Apple account and run in about a minute: `./tests.py`.

Another project to look at: [icloud-linux](https://github.com/IsmaeelAkram/icloud-linux),
which has its own file system and keeps a local copy of iCloud Drive.

MIT licence. Not affiliated with Apple. iCloud is a trademark of Apple Inc.
