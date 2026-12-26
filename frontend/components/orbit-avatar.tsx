import { useId } from "react"

// ORBIT, el asistente. Un planetita-robot: cabeza redonda con una pantalla
// por cara, un anillo dorado inclinado (el mismo gesto que el astrolabio del
// logo) y una antena que termina en el planeta rosa fuera de órbita, que es
// la marca. El rosa queda solo ahí: en el sistema, rosa quiere decir "raro".
// Es un diseño propio, no la copia de ningún personaje.
//
// Flota (sube y baja) y parpadea; "thinking" hace latir la antena mientras
// responde. Con "reducir movimiento" queda quieto.
export function OrbitAvatar({ size = 32, thinking = false }: { size?: number; thinking?: boolean }) {
  const id = useId().replace(/:/g, "")
  return (
    <svg
      className={`orbit-avatar${thinking ? " is-thinking" : ""}`}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role="img"
      aria-label="ORBIT"
    >
      <defs>
        <radialGradient id={`${id}-head`} cx="40%" cy="32%" r="75%">
          <stop offset="0%" stopColor="#fffaf0" />
          <stop offset="70%" stopColor="#e9e0f4" />
          <stop offset="100%" stopColor="#bfb3dc" />
        </radialGradient>
        <radialGradient id={`${id}-glow`}>
          <stop offset="0%" stopColor="#8fd3ff" stopOpacity="0.55" />
          <stop offset="100%" stopColor="#8fd3ff" stopOpacity="0" />
        </radialGradient>
        <filter id={`${id}-soft`} x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur stdDeviation="1.1" />
        </filter>
        {/* El anillo pasa por detrás de la cabeza arriba y por delante abajo. */}
        <clipPath id={`${id}-back`}>
          <rect x="0" y="0" width="64" height="33" />
        </clipPath>
        <clipPath id={`${id}-front`}>
          <rect x="0" y="33" width="64" height="31" />
        </clipPath>
      </defs>

      {/* brillo debajo: se lee como que flota */}
      <ellipse className="oa-shadow" cx="32" cy="58" rx="13" ry="3.2" fill={`url(#${id}-glow)`} />

      <g className="oa-body">
        <g transform="rotate(-16 32 33)">
          <ellipse cx="32" cy="33" rx="28" ry="7.5" fill="none" stroke="#e3c07f" strokeOpacity="0.55" strokeWidth="1.6" clipPath={`url(#${id}-back)`} />
        </g>

        {/* antena con el planeta rosa */}
        <line x1="32" y1="14.5" x2="32" y2="7.5" stroke="#e3c07f" strokeWidth="1.6" strokeLinecap="round" />
        <circle className="oa-tip-glow" cx="32" cy="5.6" r="4.4" fill="#f0559a" opacity="0.35" filter={`url(#${id}-soft)`} />
        <circle className="oa-tip" cx="32" cy="5.6" r="2.5" fill="#f0559a" />

        {/* cabeza */}
        <circle cx="32" cy="33" r="18.5" fill={`url(#${id}-head)`} />
        {/* pantalla */}
        <circle cx="32" cy="32" r="12.6" fill="#0b0930" />
        <circle cx="32" cy="32" r="12.6" fill="none" stroke="#fffaf0" strokeOpacity="0.5" strokeWidth="0.8" />
        <path d="M24.5 26.5 a10 10 0 0 1 7 -4.6" fill="none" stroke="#ffffff" strokeOpacity="0.28" strokeWidth="1.4" strokeLinecap="round" />

        {/* ojos y sonrisa, en celeste luminoso */}
        <g className="oa-eyes" fill="#8fd3ff">
          <rect x="25.6" y="27.4" width="4.2" height="6.4" rx="2.1" />
          <rect x="34.2" y="27.4" width="4.2" height="6.4" rx="2.1" />
        </g>
        <g filter={`url(#${id}-soft)`} opacity="0.6" fill="#8fd3ff">
          <rect x="25.6" y="27.4" width="4.2" height="6.4" rx="2.1" />
          <rect x="34.2" y="27.4" width="4.2" height="6.4" rx="2.1" />
        </g>
        <path d="M29.2 36.6 q2.8 2.2 5.6 0" fill="none" stroke="#8fd3ff" strokeWidth="1.5" strokeLinecap="round" />

        <g transform="rotate(-16 32 33)">
          <ellipse cx="32" cy="33" rx="28" ry="7.5" fill="none" stroke="#e3c07f" strokeWidth="1.8" clipPath={`url(#${id}-front)`} />
        </g>
      </g>
    </svg>
  )
}
