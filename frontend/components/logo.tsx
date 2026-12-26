// La marca cuenta el producto en un símbolo: un sistema dibujado como un
// astrolabio, con planetas sobre su órbita y uno solo fuera de ella, en rosa.
// Ese es el mundo raro. Línea dorada fina, como el instrumento de "La historia".

export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" fill="none" aria-hidden="true" className="logo-mark">
      <defs>
        <radialGradient id="lm-glow">
          <stop offset="0" stopColor="#f0559a" stopOpacity="0.9" />
          <stop offset="1" stopColor="#f0559a" stopOpacity="0" />
        </radialGradient>
      </defs>
      {/* aro exterior con cuatro marcas, como un limbo graduado */}
      <circle cx="24" cy="24" r="21.5" stroke="#e3c07f" strokeOpacity="0.45" strokeWidth="0.8" />
      <path d="M24 1.5v3.2M24 43.3v3.2M1.5 24h3.2M43.3 24h3.2" stroke="#e3c07f" strokeWidth="1" />
      {/* la órbita, inclinada */}
      <ellipse cx="24" cy="24" rx="17" ry="7.2" transform="rotate(-24 24 24)" stroke="#e3c07f" strokeWidth="1.1" />
      {/* la estrella */}
      <path d="M24 18.6l1.3 4.1 4.1 1.3-4.1 1.3-1.3 4.1-1.3-4.1-4.1-1.3 4.1-1.3z" fill="#f4ead2" />
      {/* planetas en su órbita */}
      <circle cx="9.2" cy="30.3" r="1.7" fill="#f4ead2" />
      <circle cx="37.9" cy="17.4" r="1.4" fill="#f4ead2" />
      <circle cx="29.6" cy="29.4" r="1.1" fill="#f4ead2" />
      {/* el raro: fuera de la órbita */}
      <circle cx="35.5" cy="36.5" r="5.5" fill="url(#lm-glow)" />
      <circle cx="35.5" cy="36.5" r="2.2" fill="#f0559a" />
    </svg>
  )
}

export function Logo() {
  return (
    <span className="logo">
      <LogoMark />
      <span className="logo-type">
        <span className="logo-name">
          <i>Odd</i> Worlds
        </span>
        <span className="logo-tag">mundos fuera de órbita</span>
      </span>
    </span>
  )
}
