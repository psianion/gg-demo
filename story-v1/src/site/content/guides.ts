// The written guides, by docs slug. A page in docs.ts is listed once its body is here. Every label in quotes
// is the wording in the app at map-goblin c402ac7a (22 December 2026), and the commands are its README's:
// check both against the product again when a guide is touched. The guides say GM; a quoted label keeps the
// app's own word, which is still DM in places.

/** a paragraph, numbered steps, a plain list, or commands to copy */
export type GuideBlock = string | { steps: string[] } | { points: string[] } | { code: string };

export interface GuideSection {
  heading?: string;
  body: GuideBlock[];
}

export const guides: Record<string, GuideSection[]> = {
  install: [
    {
      body: [
        'Good Goblin runs in Docker on your own computer. You need Docker with Compose, which Docker Desktop includes, and Git.',
      ],
    },
    {
      heading: 'Start it',
      body: [
        'Open a terminal and run:',
        { code: 'git clone https://github.com/psianion/map-goblin.git\ncd map-goblin\ndocker compose pull\ndocker compose up -d' },
        'It runs in the background and starts again with Docker. To stop it, run this in the same folder:',
        { code: 'docker compose stop' },
      ],
    },
    {
      heading: 'Open the tools',
      body: [
        {
          points: [
            'Canvas, the map editor: http://localhost:5621',
            'Table, the live table: http://localhost:5622',
            'Handouts, the card editor: http://localhost:5623',
          ],
        },
        'Those addresses work on the computer that runs Docker. Other devices on your home network use that computer\'s address in place of localhost.',
      ],
    },
    {
      heading: 'Keep the admin pass',
      body: [
        'The first time it starts, the game server prints an admin pass in its log. You need it to host a game and to publish a map from Canvas. Read it with:',
        { code: 'docker compose logs game-server' },
        'Write it down. Only a scrambled copy is stored, so it cannot be shown again, and that line leaves the log when you update.',
        'If you lose the pass, the only way back is a new one, and that costs every campaign on the server. The README on GitHub has the commands.',
      ],
    },
    {
      heading: 'Players outside your home',
      body: [
        'As installed, the table is for your computer and your home network. Two extras are off until you turn them on: a Cloudflare Tunnel, which lets players in from elsewhere, and Familiar, the Discord bot. The README on GitHub says what each one needs.',
      ],
    },
  ],

  'join-a-game': [
    {
      body: [
        'You need the invite link or the six-character invite code from your GM, and a browser. There is nothing to install.',
      ],
    },
    {
      heading: 'Take a seat',
      body: [
        {
          steps: [
            'Open the invite link. It shows the campaign and the scene it is on. If you only have the code, open the table\'s home page, choose "Join a game", type the "Invite code" and press "Join".',
            'Type "Your name" and press "Take a seat".',
          ],
        },
        'If the campaign is run from a Discord server, you are asked to "Continue with Discord" instead. That shares your Discord name and avatar, and that you are a member of that server. "Join as a guest" shows only if your GM allows guests.',
      ],
    },
    {
      heading: 'Pick your character in the lobby',
      body: [
        'You wait in the lobby until the GM starts the table.',
        {
          steps: [
            'Click a free character to play it. Or choose "Make your own", type "Your character\'s name" and press "Make character".',
            'The card becomes "Your seat". Under Token, press "Choose a picture", set "Zoom" and "Ring", and press "Save".',
            'To swap, press "Choose a different character".',
          ],
        },
        'Your GM can turn off making your own character. Then you pick one of theirs.',
        'If you have a character on D&D Beyond, you can play from that sheet. See "Play from your D&D Beyond sheet".',
      ],
    },
    {
      heading: 'At the table',
      body: [
        'When the GM starts, the lobby clears and the view moves to your token.',
        {
          points: [
            'Move: drag your token. The table tells you when the way is blocked, when you have not been that way yet, or when the GM has locked movement.',
            'Doors: stand next to a door and double-click it.',
            'Tools: "Select", "Ping" and "Measure". Press F to find your token.',
            'Rolls: use the dice buttons on the roll bar, or press / and type a formula. Choose "Normal", "Adv" or "Dis", and "Public" or "To DM".',
            'When the GM asks for a check or a save, a roll button appears. Press it.',
            'On the right: "Character" for hit points and conditions, "Journal" and "Log".',
            'Handouts from the GM pop up on your screen. "Hide for me" puts one away.',
            'On a phone, the bar at the bottom has "Map", "Character", "Log" and "Find me".',
          ],
        },
      ],
    },
    {
      heading: 'Coming back',
      body: [
        {
          points: [
            'Open the same link in the same browser and press "Continue as" with your name. The table\'s home page also lists your games with "Rejoin".',
            'Your seat is kept for 30 days in that browser.',
            'On another browser or device, join under the same name to get your character back.',
            'If you see "This seat is open in another tab or device.", press "Use it here".',
          ],
        },
      ],
    },
  ],

  'host-your-first-table': [
    {
      body: [
        'You need a running Good Goblin server and its admin pass. Hosting is in closed beta: ask on our Discord for access.',
        'If you run the server yourself, the admin pass is printed in the game server\'s log the first time it starts. Write it down. Only a scrambled copy is stored, so it cannot be shown again. "Install Good Goblin" has the steps.',
      ],
    },
    {
      heading: 'Make a campaign',
      body: [
        {
          steps: [
            'Open the table in your browser, at the address your players will use. The invite link is built from the address in your address bar, so a table opened at "localhost" gives a link that works only on your computer.',
            'Under "Host a game", press "Use the host pass".',
            'Type the "Admin pass" and press "Continue". It is asked for once: this browser stays signed in as GM of each campaign for 30 days.',
            'Under "New campaign", type a name and press "Create campaign".',
            'If you like, press "Add a cover", place the picture and press "Save cover". Players see it on the join page and in the lobby.',
          ],
        },
      ],
    },
    {
      heading: 'Add a map',
      body: [
        {
          points: [
            '"Bring a .ggvtt file": a map saved from the editor.',
            '"Blank map": an empty map to start on.',
            'Or press "Publish" in the editor and pick this campaign. See "Your first map".',
          ],
        },
      ],
    },
    {
      heading: 'Open the table',
      body: [
        {
          steps: [
            'Under "Open on this scene", pick the map.',
            'Under "Where the party starts", choose "Party start", "Centre of the map", "Start dark" or a room.',
            'Press "Open the table".',
          ],
        },
      ],
    },
    {
      heading: 'Invite your players and start',
      body: [
        {
          steps: [
            'The "Invite your players" card shows the invite code, the link and a QR code. Press "Copy link" and send it. Later, the "Invite" button at the top right brings the card back.',
            'Players arrive in the lobby. The strip reads "Not started" and counts who is ready.',
            '"Lobby settings" holds "Players can make their own character", "Show the scene in the lobby" and "Set party start".',
            'When everyone has a seat, press "Start the table".',
          ],
        },
      ],
    },
    {
      heading: 'On the night',
      body: [
        {
          points: [
            'Pause: "Session", then "Pause the table", or Shift+P.',
            'Stop tokens moving: "Session", then "Lock token movement".',
            'Change map: the arrow by the scene name, then "Prepare" or "Switch now".',
            'Fog is off until you turn it on in the "Fog" tab.',
            'Undo a slip: Ctrl+Z, or Cmd+Z on a Mac.',
            'Finish: "Session", then "End session". This also retires the invite code.',
          ],
        },
      ],
    },
  ],

  'invite-your-players': [
    {
      body: [
        'The invite appears when you open the table. After that, the "Invite" button at the top right shows it again. On a campaign that is not linked to Discord, players need no account.',
      ],
    },
    {
      heading: 'Three ways in',
      body: [
        {
          points: [
            'The link: press "Copy link" and send it. It is your table\'s address, then /join/ and the code.',
            'The code: six characters. A player opens the table\'s home page, chooses "Join a game" and types it.',
            'The QR code: for phones at the table.',
          ],
        },
      ],
    },
    {
      heading: 'Check the address first',
      body: [
        'The link uses the address in your own address bar. If you opened the table at "localhost", the link works only on your computer. Open the table at the address your players can reach, then copy the link.',
        'On an address that starts with http and not https, your browser may not let "Copy link" copy anything. Read the code out, or show the QR code.',
      ],
    },
    {
      heading: 'How long it lasts',
      body: [
        'The code lasts as long as the session. "End session" retires it. "Reset session…" retires it too, clears the players\' seats and characters, and gives you a new link.',
        'A player who comes back opens the same link and gets their seat again. Seats are kept for 30 days in their browser.',
      ],
    },
  ],

  'your-first-map': [
    {
      body: [
        'This makes one lit room with a door, some furniture and a place for the party to start, then sends it to your table. On your own server the editor is at http://localhost:5621.',
        'Maps save on their own, in this browser only. To keep copies, press "Download all" on the editor\'s home page.',
      ],
    },
    {
      heading: 'Start a map',
      body: [
        {
          steps: [
            'On the home page, click "New map".',
            'Under "Start from", choose "Blank".',
            'Give it a "Name". Leave "Size" at 30×30 and pick a "Ground".',
            'Press "Create map".',
          ],
        },
      ],
    },
    {
      heading: 'Build the room',
      body: [
        {
          steps: [
            'Room: press U, then R, for "Draw room". Drag a rectangle. The floor and its walls land together.',
            'Door: press D, then S, for "Door". Keep "Style" on "Single" and click a wall. Double-click a door to open or shut it.',
            'Light: press E, then L, for "Light". Pick "Torch" under "Presets" and click the map. The first light turns the lit preview on. Press I to switch it.',
            'Furniture: press O, then S, for "Stamp". Pick a prop in the "Assets" panel and click the map. The mouse wheel turns it and F mirrors it.',
            'Name: press X, then A, for "Label". Pick the "Room name" style, click in the room, type and press Enter. Players see a label only if "Visible to players" is on.',
          ],
        },
        'Each tool is also on the rail at the left: "Rooms", "Design", "Environment", "Objects" and "Text".',
      ],
    },
    {
      heading: 'Set where the party starts',
      body: [
        {
          steps: [
            'Press U and open the "Rooms list".',
            'Right-click your room and choose "Start the table here".',
          ],
        },
      ],
    },
    {
      heading: 'Fix a mistake',
      body: [
        {
          points: [
            'Undo with Ctrl+Z and redo with Ctrl+Y. On a Mac, use Cmd.',
            'Click a thing with "Select" (V) and press Delete to remove it.',
            'Press ? for every keyboard shortcut.',
          ],
        },
      ],
    },
    {
      heading: 'Send it to your table',
      body: [
        {
          steps: [
            'Press "Publish" at the top right.',
            'The first time, type the "Admin pass" of your table server and press "Continue".',
            'Pick a campaign, or choose "Create new campaign".',
            'When it says "Published to" and your campaign, press "Open the table". A new tab opens with you as the GM.',
          ],
        },
        'To change the map later, edit it and press "Publish" again.',
        'You can also save the map as a file: open the "More" menu (…), choose "Export…" and pick "Map file". Add that .ggvtt file to a campaign with "Bring a .ggvtt file".',
      ],
    },
    {
      heading: 'Already have a map?',
      body: [
        {
          points: [
            'A picture: "New map", then "Image". Drop the picture in, use it as a "Battlemap" and press "Create & line up grid".',
            'From another tabletop: "New map", then "VTT files". It takes Universal VTT files and Foundry scenes, with their walls, doors and lights.',
          ],
        },
      ],
    },
  ],

  'dnd-beyond-sheets': [
    {
      body: [
        'Beyond20 is a free browser extension that sends rolls from a D&D Beyond sheet to a tabletop. With it, your sheet\'s rolls, hit points and conditions reach the Good Goblin table on their own.',
        'You need a computer with Chrome or Firefox, and your sheet and the table open in the same browser.',
      ],
    },
    {
      heading: 'Set it up once',
      body: [
        {
          steps: [
            'Install Beyond20 from beyond20.here-for-more.info.',
            'Join your game and stay in the lobby. Under "Play from your D&D Beyond sheet", the chip reads "Beyond20 not found". Press "Set it up".',
            'Press "Copy" beside the line it shows. The line is your table\'s address followed by /*.',
            'Open Beyond20 Options from its toolbar icon. Add the line to the list of custom domains, press Apply, and allow the permission your browser asks for.',
            'Reload the table. The chip now reads "Beyond20 connected".',
          ],
        },
        'The set-up steps show only in the lobby, so do this before the GM starts.',
      ],
    },
    {
      heading: 'Link your sheet',
      body: [
        {
          steps: [
            'Open your D&D Beyond sheet in another tab, or refresh it if it is already open.',
            'Back in the lobby, a card headed "From D&D Beyond" shows your character. Press "Play as" with its name.',
            'If you had already picked a character, press "Link this sheet to" that character instead.',
          ],
        },
        'If you open your sheet after the game has started, the table asks whether to link it to your token. Press "Link". It always asks first.',
      ],
    },
    {
      heading: 'What reaches the table',
      body: [
        {
          points: [
            'Rolls, with advantage and disadvantage, and natural 20s and 1s marked.',
            'Attacks, with the roll to hit and the damage.',
            'Spells, items and traits you send from the sheet, as cards with their description.',
            'Hit points and armor class, on your token. You and the GM see them, unless the GM shows hit points to everyone.',
            'Conditions, as icons on your token.',
            'Initiative, when the GM is rolling for an encounter.',
            'A check or save the GM asked for: roll it from your sheet and it answers the request.',
          ],
        },
        'A roll you whisper in Beyond20 goes to the GM only.',
      ],
    },
    {
      heading: 'Good to know',
      body: [
        {
          points: [
            'It goes one way. The table reads your sheet and never changes it, so take damage and heal on the sheet.',
            'The conditions on your sheet replace the ones on your token.',
            'Each table address needs its own line in Beyond20. A new table means adding a new line.',
            'To unlink, go to "Your seat" in the lobby and press "Unlink".',
          ],
        },
      ],
    },
    {
      heading: 'For the GM',
      body: [
        'There is nothing to set up. Leave "Players can make their own character" on in "Lobby settings", or make each character first so the player can link a sheet to it.',
        'A linked sheet shows on the party rail, with "Open sheet". Attack rolls in the log get "Apply to…", to take the damage off a token.',
      ],
    },
  ],

  updating: [
    {
      body: ['Every change to Good Goblin is published as a new build. Updating pulls the latest one.'],
    },
    {
      heading: 'Update',
      body: [
        'In the map-goblin folder, run:',
        { code: 'git pull\ndocker compose pull\ndocker compose up -d' },
      ],
    },
    {
      heading: 'What is kept',
      body: [
        {
          points: [
            'Campaigns, published maps and session recordings are stored in a Docker volume. An update does not touch it.',
            'Maps in the editor are saved in your browser, not on the server, so they stay as they are.',
            'The admin pass stays the same. The log line that showed it is gone after an update, so write the pass down first.',
          ],
        },
      ],
    },
    {
      heading: 'Go back to an older build',
      body: [
        'Each build is also tagged with its commit: sha-1a2b3c4 is the build of commit 1a2b3c4. To run an exact build, name its tag when you start:',
        { code: 'MAP_GOBLIN_TAG=sha-1a2b3c4 docker compose up -d' },
        'In PowerShell, set the tag first:',
        { code: '$env:MAP_GOBLIN_TAG = "sha-1a2b3c4"\ndocker compose up -d' },
      ],
    },
  ],
};
