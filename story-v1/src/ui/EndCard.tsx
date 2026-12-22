import { useNavigate } from 'react-router';
import HeroWordmark from '../hero/HeroWordmark';
import { links } from '../site/content/links';

// The card that floats over the stage at the end of the story (Overlay.tsx), the goblin looking over its top
// edge: the way into the Discord, and links to the three products on the homepage.

export default function EndCard() {
  const go = useNavigate();
  return (
    <section className="card" aria-label="Join the Discord">
      <div className="card-mark">
        <HeroWordmark />
      </div>
      <p className="card-line">The Game Master&rsquo;s backstage. Free, open source and on your own machine.</p>
      <a className="card-join" href={links.discord.href}>
        Join the Discord
      </a>
      <div className="card-links">
        <button type="button" onClick={() => go('/#map-editor')}>The map editor</button>
        <button type="button" onClick={() => go('/#live-table')}>The live table</button>
        <button type="button" onClick={() => go('/#discord-bot')}>The Discord bot</button>
      </div>
    </section>
  );
}
