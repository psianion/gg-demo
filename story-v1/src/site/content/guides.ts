// The written guides, by docs slug. A page in docs.ts is listed once its body is here. Every label in quotes
// is the wording in the app at map-goblin 4c0b5653 (28 December 2026): check it against the product again when a
// guide is touched. The guides say GM; a quoted label keeps the app's own word, which is still DM in places.

/** a picture of the app, taken by shots/; its size and its ring are in shots.ts */
export interface Shot {
  /** the file's name in public/guides/<slug>/, without its ending */
  name: string;
  alt: string;
}

export interface GuideStep {
  title: string;
  text: string;
  shot?: Shot;
  /** one more line, for the exception */
  note?: string;
  optional?: boolean;
}

export interface GuideQuestion {
  q: string;
  a: string;
  shot?: Shot;
  /** the docs slug of a guide to send the reader on to, shown after the answer */
  see?: string;
}

/** a guide in steps with pictures, and short questions after them */
export interface Guide {
  /** the whole answer in two or three sentences: the first words under the h1 */
  answer: string;
  need?: string;
  steps: GuideStep[];
  questions: GuideQuestion[];
  /** the day its labels and shots were last checked against the product, as 2026-12-28 */
  checked: string;
}

export const guides: Record<string, Guide> = {
  'join-a-game': {
    answer:
      'Open the invite link from your GM, type your name and press "Take a seat". Then pick a character in the lobby and wait for the GM to start. It all runs in your browser, so there is nothing to install.',
    need: 'The invite link or the six-character invite code from your GM.',
    steps: [
      {
        title: 'Take a seat',
        text: 'Open the invite link, type "Your name" and press "Take a seat".',
        shot: { name: 'take-a-seat', alt: 'The join page of a game called The Sunless Road, with the name Mira typed in and the "Take a seat" button marked.' },
      },
      {
        title: 'Pick a character',
        text: 'In the lobby, click a free character to play it. Its card becomes "Your seat".',
        note: 'Changed your mind? Press "Choose a different character".',
        shot: { name: 'pick-a-character', alt: 'The row of characters in the lobby: your own empty seat, Bram and Yara, both free, and "Make your own". Bram is marked.' },
      },
      {
        title: 'Or make your own',
        text: 'Choose "Make your own", type "Your character\'s name" and press "Make character".',
        note: 'Your GM can turn this off. Then you pick one of theirs.',
        optional: true,
        shot: { name: 'make-your-own', alt: 'The form for a new character, with the name Thistle typed in and the "Make character" button marked.' },
      },
      {
        title: 'Add a token picture',
        text: 'On "Your seat", press "Choose a picture", set "Zoom" and "Ring", then press "Save".',
        optional: true,
        shot: { name: 'token-picture', alt: '"Your seat" with a goblin\'s face as the token, the "Zoom" slider, the "Ring" colors, and the "Save" button marked.' },
      },
      {
        title: 'Wait for the GM to start',
        text: 'When the GM starts, the lobby clears and the view moves to your token.',
      },
    ],
    questions: [
      {
        q: 'I only have a code, not a link. How do I join?',
        a: 'Open the Table\'s home page, type the code under "Invite code" and press "Join".',
        shot: { name: 'invite-code', alt: '"Join a game" on the Table\'s home page, with a six-character code typed in and the "Join" button marked.' },
      },
      {
        q: 'Why does it ask me to continue with Discord?',
        a: 'The campaign is run from a Discord server. "Continue with Discord" shares your Discord name and avatar, and that you are a member of that server. "Join as a guest" shows only if your GM allows guests.',
      },
      {
        q: 'How do I move and open doors?',
        a: 'Drag your token to move. To open a door, stand next to it and double-click it. Press F to find your token.',
      },
      {
        q: 'How do I roll dice?',
        a: 'Use the dice buttons on the roll bar, or press / and type a formula. When the GM asks for a check or a save, a roll button appears: press it.',
      },
      {
        q: 'Can I play from my D&D Beyond character?',
        a: 'Yes, with the Beyond20 browser extension.',
        see: 'dnd-beyond-sheets',
      },
      {
        q: 'Does it work on a phone?',
        a: 'Yes. The bar at the bottom has "Map", "Character", "Log" and "Find me".',
        shot: { name: 'phone-bar', alt: 'The bar at the bottom of the Table on a phone: "Map", "Character", "Log" and "Find me".' },
      },
      {
        q: 'How do I get back in next session?',
        a: 'Open the same link in the same browser and press "Continue as" with your name. Your seat is kept there for 30 days. On another device, join under the same name to get your character back.',
      },
      {
        q: 'It says "This seat is open in another tab or device." What now?',
        a: 'Press "Use it here".',
      },
    ],
    checked: '2026-12-28',
  },

  'host-your-first-table': {
    answer:
      'Sign in as the GM with the host pass, make a campaign and give it a map. Then press "Open the table", send your players the invite link, and press "Start the table" when everyone has a seat.',
    need: 'The admin pass for the Table. Hosting is in closed beta: ask on our Discord for access.',
    steps: [
      {
        title: 'Sign in as the GM',
        text: 'On the Table\'s home page, press "Use the host pass" under "Host a game". Type the "Admin pass" and press "Continue".',
        note: 'It is asked for once. This browser stays signed in as GM of each campaign for 30 days.',
        shot: { name: 'use-the-host-pass', alt: '"Host a game" on the Table\'s home page, with the "Use the host pass" button marked.' },
      },
      {
        title: 'Make a campaign',
        text: 'Under "New campaign", type a name and press "Create campaign".',
        note: 'To give it a picture, press "Add a cover", place it and press "Save cover". Players see it on the join page and in the lobby.',
        shot: { name: 'new-campaign', alt: 'The "New campaign" form, with the name The Sunless Road typed in and the "Create campaign" button marked.' },
      },
      {
        title: 'Add a map',
        text: 'Press "Blank map" for an empty one, or "Bring a .ggvtt file" for a map saved from Canvas.',
        note: 'From Canvas, "Publish" sends a map straight to this campaign.',
        shot: { name: 'add-a-map', alt: 'The two ways to add a map, side by side: "Bring a .ggvtt file" and "Blank map".' },
      },
      {
        title: 'Open the table',
        text: 'Under "Open on this scene", pick the map. Under "Where the party starts", pick a spot. Then press "Open the table".',
        shot: { name: 'open-the-table', alt: 'The campaign with the map The Old Mill and "Party start" picked, and the "Open the table" button marked.' },
      },
      {
        title: 'Invite your players',
        text: 'The "Invite your players" card shows the code, the link and a QR code. Press "Copy link" and send it.',
        note: 'The "Invite" button at the top right brings the card back.',
        shot: { name: 'invite-card', alt: 'The "Invite your players" card with a six-character code and the invite link, and the "Copy link" button marked.' },
      },
      {
        title: 'Start the table',
        text: 'Players arrive in the lobby. When everyone has a seat, press "Start the table".',
        shot: { name: 'start-the-table', alt: 'The GM\'s lobby strip, reading "Not started", with "Lobby settings" and the "Start the table" button marked.' },
      },
    ],
    questions: [
      {
        q: 'What do my players need to do?',
        a: 'Open the link, type a name and pick a character. Nothing to install.',
        see: 'join-a-game',
      },
      {
        q: 'Can players make their own characters?',
        a: 'Yes, unless you turn it off. "Lobby settings" holds "Players can make their own character", "Show the scene in the lobby" and "Set party start".',
        shot: { name: 'lobby-settings', alt: '"Lobby settings", with "Players can make their own character" and "Show the scene in the lobby" switched on, and "Set party start" below.' },
      },
      {
        q: 'Why can my players see the whole map?',
        a: 'Fog is off until you turn it on in the "Fog" tab.',
      },
      {
        q: 'How do I pause the game?',
        a: 'Open "Session" and choose "Pause the table", or press Shift+P. "Lock token movement" in the same menu stops tokens moving.',
      },
      {
        q: 'How do I change the map during a game?',
        a: 'Press the arrow by the scene name, then choose "Prepare" or "Switch now".',
      },
      {
        q: 'How do I undo a mistake?',
        a: 'Press Ctrl+Z, or Cmd+Z on a Mac.',
      },
      {
        q: 'How do I end the game?',
        a: 'Open "Session" and choose "End session". This also retires the invite code.',
      },
    ],
    checked: '2026-12-28',
  },

  'invite-your-players': {
    answer:
      'Open the table and press "Copy link" on the "Invite your players" card, then send the link to your players. They can also type the six-character code or scan the QR code. On a campaign that is not linked to Discord, players need no account.',
    need: 'A campaign with its table open.',
    steps: [
      {
        title: 'Open the invite',
        text: 'The "Invite your players" card appears when you open the table. Later, press "Invite" at the top right to see it again.',
        shot: { name: 'invite-button', alt: 'Part of the bar at the top right of the table, with the "Invite" button marked.' },
      },
      {
        title: 'Send the link',
        text: 'Press "Copy link" and send it to your players.',
        shot: { name: 'invite-card', alt: 'The "Invite your players" card with a six-character code and the invite link, and the "Copy link" button marked.' },
      },
      {
        title: 'Or share the code',
        text: 'Read out the six-character code. A player opens the Table\'s home page, types it under "Invite code" and presses "Join".',
        optional: true,
        shot: { name: 'invite-code', alt: '"Join a game" on the Table\'s home page, with a six-character code typed in and the "Join" button marked.' },
      },
      {
        title: 'Or show the QR code',
        text: 'For phones at the table: players scan the QR code on the card.',
        optional: true,
      },
    ],
    questions: [
      {
        q: 'Do my players need an account?',
        a: 'No. If the campaign is run from a Discord server, they are asked to "Continue with Discord", unless you allow guests.',
      },
      {
        q: 'How long does an invite last?',
        a: 'As long as the session. "End session" retires the code.',
      },
      {
        q: 'What does "Reset session…" do?',
        a: 'It retires the code, clears the players\' seats and characters, and gives you a new link.',
      },
      {
        q: 'A player dropped out. How do they get back in?',
        a: 'They open the same link and get their seat again. Seats are kept for 30 days in their browser.',
        see: 'join-a-game',
      },
    ],
    checked: '2026-12-28',
  },

  'your-first-map': {
    answer:
      'In Canvas, start a blank map, drag out a room, click a wall to add a door and click the floor to place a torch. Then press "Publish" to send it to your table. Maps save on their own, in this browser.',
    steps: [
      {
        title: 'Start a map',
        text: 'On the home page, click "New map". Choose "Blank" under "Start from", give it a "Name" and press "Create map".',
        shot: { name: 'new-map', alt: 'The top of the "New map" dialog, with "Blank" marked under "Start from" and the name The Old Mill typed in.' },
      },
      {
        title: 'Draw the room',
        text: 'Press U, then R, for "Draw room" and drag a rectangle. The floor and its walls land together.',
        note: 'Every tool is also on the rail at the left.',
        shot: { name: 'draw-room', alt: 'The panel of the "Draw room" tool, with its button marked at the top right and "Rooms list" at the bottom.' },
      },
      {
        title: 'Add a door',
        text: 'Press D, then S, for "Door". Keep "Style" on "Single" and click a wall.',
        note: 'Double-click a door to open or shut it.',
        shot: { name: 'door', alt: 'The "Style" choices for a door: "Single", "Double", "Portcullis", "Archway", "Opening" and "Stairs". "Single" is marked.' },
      },
      {
        title: 'Light it',
        text: 'Press E, then L, for "Light". Pick "Torch" under "Presets" and click the map.',
        note: 'The first light turns the lit preview on. Press I to switch it.',
        shot: { name: 'light-presets', alt: 'The light "Presets": "Torch", "Lantern", "Candle", "Brazier", "Magical" and "Darkness". "Torch" is marked.' },
      },
      {
        title: 'Set where the party starts',
        text: 'Press U and open the "Rooms list". Right-click your room and choose "Start the table here".',
        shot: { name: 'start-here', alt: 'The rooms list with the menu of Room 1 open and "Start the table here" marked.' },
      },
      {
        title: 'Send it to your table',
        text: 'Press "Publish" at the top right. The first time, type the "Admin pass" and press "Continue". Pick a campaign, then press "Open the table" when it says "Published to".',
        shot: { name: 'publish', alt: 'The "Publish to table" dialog, with the campaign The Sunless Road marked under "Pick a campaign".' },
      },
    ],
    questions: [
      {
        q: 'Where are my maps saved?',
        a: 'In this browser only, and on their own. To keep copies, press "Download all" on Canvas\'s home page.',
        shot: { name: 'download-all', alt: 'The line on Canvas\'s home page that says maps live in this browser, with the "Download all" button marked.' },
      },
      {
        q: 'How do I undo or delete something?',
        a: 'Undo with Ctrl+Z and redo with Ctrl+Y, or Cmd on a Mac. To delete, click the thing with "Select" (V) and press Delete.',
      },
      {
        q: 'How do I name a room?',
        a: 'Press X, then A, for "Label". Pick the "Room name" style, click in the room, type and press Enter. Players see a label only if "Visible to players" is on.',
      },
      {
        q: 'Can I use a map I already have?',
        a: 'Yes. For a picture, choose "New map", then "Image", drop it in, use it as a "Battlemap" and press "Create & line up grid". For a map from another tabletop, choose "VTT files": it takes Universal VTT files and Foundry scenes, with their walls, doors and lights.',
      },
      {
        q: 'How do I change a map I already published?',
        a: 'Edit it and press "Publish" again.',
      },
      {
        q: 'Can I save the map as a file?',
        a: 'Yes. Open the "More" menu (…), choose "Export…" and pick "Map file". Add that .ggvtt file to a campaign with "Bring a .ggvtt file".',
      },
      {
        q: 'Where are the keyboard shortcuts?',
        a: 'Press ? for the whole list.',
      },
    ],
    checked: '2026-12-28',
  },

  'dnd-beyond-sheets': {
    answer:
      'Install the free Beyond20 browser extension, add your table\'s address to it, and open your D&D Beyond sheet in the same browser. Your sheet\'s rolls, hit points and conditions then reach the table on their own.',
    need: 'A computer with Chrome or Firefox, and your sheet and the table open in the same browser.',
    steps: [
      {
        title: 'Install Beyond20',
        text: 'Install the extension from beyond20.here-for-more.info.',
      },
      {
        title: 'Find the set-up steps',
        text: 'Join your game and stay in the lobby. Under "Play from your D&D Beyond sheet", press "Set it up".',
        note: 'The set-up steps show only in the lobby, so do this before the GM starts.',
        shot: { name: 'set-it-up', alt: '"Play from your D&D Beyond sheet" in the lobby, reading "Beyond20 not found", with the "Set it up" button marked.' },
      },
      {
        title: 'Copy your table\'s address',
        text: 'Press "Copy" beside the line it shows. The line is your table\'s address followed by /*.',
        shot: { name: 'copy-the-line', alt: 'The two set-up steps in the lobby, with the line https://table.goodgobl.in/* and the "Copy" button beside it marked.' },
      },
      {
        title: 'Add it to Beyond20',
        text: 'Open Beyond20 Options from its toolbar icon. Add the line to the list of custom domains, press Apply, and allow the permission your browser asks for.',
      },
      {
        title: 'Reload the table',
        text: 'Reload the table. The chip now reads "Beyond20 connected".',
      },
      {
        title: 'Link your sheet',
        text: 'Open your D&D Beyond sheet in another tab, or refresh it. Back in the lobby, a card headed "From D&D Beyond" shows your character: press "Play as" with its name.',
        note: 'Already picked a character? Press "Link this sheet to" that character instead.',
      },
    ],
    questions: [
      {
        q: 'What reaches the table?',
        a: 'Rolls with advantage and disadvantage, attacks with their damage, spells, items and traits as cards, hit points and armor class, conditions, and initiative. A check or save the GM asked for is answered when you roll it from your sheet.',
      },
      {
        q: 'Who sees my hit points?',
        a: 'You and the GM, unless the GM shows hit points to everyone.',
      },
      {
        q: 'Does the table change my sheet?',
        a: 'No. It goes one way: the table reads your sheet and never changes it, so take damage and heal on the sheet. The conditions on your sheet replace the ones on your token.',
      },
      {
        q: 'I opened my sheet after the game started. Can I still link it?',
        a: 'Yes. The table asks whether to link it to your token: press "Link". It always asks first.',
      },
      {
        q: 'It stopped working at a new table. Why?',
        a: 'Each table address needs its own line in Beyond20. A new table means adding a new line.',
      },
      {
        q: 'Can I roll to the GM only?',
        a: 'Yes. A roll you whisper in Beyond20 goes to the GM only.',
      },
      {
        q: 'How do I unlink my sheet?',
        a: 'Go to "Your seat" in the lobby and press "Unlink".',
      },
      {
        q: 'What does the GM need to set up?',
        a: 'Nothing. Leave "Players can make their own character" on in "Lobby settings", or make each character first so the player can link a sheet to it. A linked sheet shows on the party rail with "Open sheet", and attack rolls in the log get "Apply to…" to take the damage off a token.',
      },
    ],
    checked: '2026-12-28',
  },
};
