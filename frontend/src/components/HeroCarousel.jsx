import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import './HeroCarousel.css';

const SLIDES = [
  {
    id: 'fresher',
    badge: 'Fresher Starter',
    title: 'Kit out your hostel room on day one',
    copy: 'Mattresses, kettles, study lamps, and first-year textbooks from seniors at your institution.',
    ctaLabel: 'Explore Fresher Starter',
    to: '/fresher-starter',
    tone: 'forest',
  },
  {
    id: 'midstay',
    badge: 'Mid-Stay Swaps',
    title: 'Swap or upgrade gear mid-semester',
    copy: 'Trade calculators, lab coats, routers, and electronics with students nearby.',
    ctaLabel: 'Browse swaps & sales',
    to: '/browse',
    tone: 'amber',
  },
  {
    id: 'leavers',
    badge: "Leavers' Clearance",
    title: 'Moving out? Clear your room fast',
    copy: 'Set your move-out date so incoming students pick up your items before you graduate.',
    ctaLabel: "View Leavers' Clearance",
    to: '/leavers-clearance',
    tone: 'slate',
  },
];

export default function HeroCarousel() {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    if (paused) return undefined;
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (reduced) return undefined;
    const id = setInterval(() => {
      setIndex((prev) => (prev + 1) % SLIDES.length);
    }, 5000);
    return () => clearInterval(id);
  }, [paused]);

  const slide = SLIDES[index];

  function handlePrev() {
    setIndex((prev) => (prev - 1 + SLIDES.length) % SLIDES.length);
  }

  function handleNext() {
    setIndex((prev) => (prev + 1) % SLIDES.length);
  }

  return (
    <div
      className={`hero-carousel hero-carousel--${slide.tone}`}
      role="region"
      aria-roledescription="carousel"
      aria-label="Student lifecycle highlights"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <div className="hero-carousel-slide" key={slide.id}>
        <span className="hero-carousel-badge">{slide.badge}</span>
        <h2 className="hero-carousel-title">{slide.title}</h2>
        <p className="hero-carousel-copy">{slide.copy}</p>
        <Link to={slide.to} className="btn btn-accent hero-carousel-cta">
          {slide.ctaLabel}
        </Link>
      </div>

      <div className="hero-carousel-controls">
        <div className="hero-carousel-dots" role="tablist" aria-label="Choose a slide">
          {SLIDES.map((item, i) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={i === index}
              aria-label={`Slide ${i + 1}: ${item.badge}`}
              className={`hero-carousel-dot${i === index ? ' is-active' : ''}`}
              onClick={() => setIndex(i)}
            />
          ))}
        </div>
        <div className="hero-carousel-arrows">
          <button
            type="button"
            className="hero-carousel-arrow"
            aria-label="Previous slide"
            onClick={handlePrev}
          >
            Prev
          </button>
          <button
            type="button"
            className="hero-carousel-arrow"
            aria-label="Next slide"
            onClick={handleNext}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
