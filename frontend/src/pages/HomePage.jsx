import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import FeaturedStrip from '../components/FeaturedStrip';
import HeroCarousel from '../components/HeroCarousel';
import { useAuth } from '../context/useAuth';
import { useCategories } from '../hooks/useTaxonomy';
import { HOME_MEDIA } from '../utils/homeMedia';
import './HomePage.css';

const STAGE_CARDS = [
  {
    id: 'fresher',
    stage: 'Stage 1 · Move In',
    title: 'Fresher Starter',
    copy: 'Just started? Grab mattresses, kettles, lamps, and first-year books from seniors.',
    image: HOME_MEDIA.fresherStage,
    imageAlt: 'Hostel room furniture and essentials for incoming students',
    cta: 'Shop Fresher Starter',
    to: '/fresher-starter',
  },
  {
    id: 'midstay',
    stage: 'Stage 2 · Mid-Sem',
    title: 'Mid-Stay Swaps',
    copy: 'Need a better laptop, calculator, or lab coat? Buy or swap with students nearby.',
    image: HOME_MEDIA.midStayStage,
    imageAlt: 'Student laptop and electronics for mid-semester swaps',
    cta: 'Browse swaps & sales',
    to: '/browse',
  },
  {
    id: 'leavers',
    stage: 'Stage 3 · Move Out',
    title: "Leavers' Clearance",
    copy: 'Moving out or graduating? Sell your hostel items fast before you travel home.',
    image: HOME_MEDIA.leaversStage,
    imageAlt: 'Kitchen appliances and hostel items ready for clearance',
    cta: "View Leavers' Clearance",
    to: '/leavers-clearance',
  },
];

export default function HomePage() {
  const { isAuthenticated } = useAuth();
  const { categories } = useCategories();
  const [searchQuery, setSearchQuery] = useState('');
  const navigate = useNavigate();

  function handleSearchSubmit(event) {
    event.preventDefault();
    const trimmed = searchQuery.trim();
    navigate(trimmed ? `/browse?search=${encodeURIComponent(trimmed)}` : '/browse');
  }

  return (
    <div className="container home-page">
      <section className="hero-split" aria-labelledby="home-heading">
        <div
          className="hero-block"
          style={{
            backgroundImage: `linear-gradient(135deg, rgba(15, 23, 42, 0.9), rgba(30, 41, 59, 0.82)), url(${HOME_MEDIA.heroBanner})`,
          }}
        >
          <span className="badge-student-email">Kenyan Student Marketplace</span>
          <h1 id="home-heading" className="hero-title">
            Buy &amp; sell with students at your institution.
          </h1>
          <p className="hero-lead">
            Moving out? Clear your hostel fast. Just joined? Kit out your room for less—textbooks,
            laptops, furniture, and everyday essentials.
          </p>

          <form className="hero-search" onSubmit={handleSearchSubmit} role="search">
            <label htmlFor="home-search-input" className="sr-only">
              Search student listings
            </label>
            <input
              id="home-search-input"
              type="search"
              className="hero-search-input"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search textbooks, laptops, mattresses..."
            />
            <button type="submit" className="btn btn-accent">
              Search
            </button>
          </form>

          <div className="hero-actions">
            <Link to="/browse" className="btn btn-hero-outline">
              Browse all items
            </Link>
            {isAuthenticated ? (
              <Link to="/listings/new" className="btn btn-hero-outline">
                + Post a listing
              </Link>
            ) : (
              <Link to="/register" className="btn btn-hero-outline">
                Create free account
              </Link>
            )}
          </div>
        </div>

        <HeroCarousel />
      </section>

      {categories.length > 0 ? (
        <nav className="category-strip" aria-label="Quick categories">
          <span className="category-strip-label">Browse by category:</span>
          <div className="category-chips">
            {categories.map((cat) => (
              <Link
                key={cat.id}
                to={`/browse?category=${cat.id}`}
                className="category-chip"
              >
                {cat.name}
              </Link>
            ))}
          </div>
        </nav>
      ) : null}

      <FeaturedStrip />

      <section className="how-it-works" aria-labelledby="how-heading">
        <h2 id="how-heading" className="section-heading">
          How ComradeSoko works in 3 easy steps
        </h2>
        <div className="steps-grid">
          <div className="step-card">
            <span className="step-num">1</span>
            <h3>Find what you need</h3>
            <p>Search by institution, category, or price to spot deals near your hostel.</p>
          </div>
          <div className="step-card">
            <span className="step-num">2</span>
            <h3>Tap &ldquo;I&apos;m interested&rdquo;</h3>
            <p>We notify the seller and give you a direct WhatsApp link to message them.</p>
          </div>
          <div className="step-card">
            <span className="step-num">3</span>
            <h3>Meet in person &amp; pay</h3>
            <p>Inspect the item in daylight at a safe spot near your institution before you pay.</p>
          </div>
        </div>
      </section>

      <section className="lifecycle-section" aria-labelledby="lifecycle-heading">
        <div className="lifecycle-header">
          <h2 id="lifecycle-heading" className="section-heading">
            Shop by student stage
          </h2>
          <p className="lifecycle-subtitle">
            Pick where you are in the semester—from moving in to clearing out.
          </p>
        </div>

        <div className="lifecycle-grid">
          {STAGE_CARDS.map((card) => (
            <article key={card.id} className="lifecycle-card">
              <Link to={card.to} className="lifecycle-media">
                <img
                  src={card.image}
                  alt={card.imageAlt}
                  loading="lazy"
                  className="lifecycle-img"
                />
                <span className="lifecycle-pill">{card.stage}</span>
              </Link>
              <div className="lifecycle-body">
                <h3>{card.title}</h3>
                <p>{card.copy}</p>
                <Link to={card.to} className="btn btn-secondary btn-sm lifecycle-btn">
                  {card.cta}
                </Link>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
