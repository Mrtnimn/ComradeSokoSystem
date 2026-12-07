import { Link } from 'react-router-dom';
import { useAuth } from '../context/useAuth';
import './HomePage.css';

export default function HomePage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="container home-page">
      <section className="hero-block" aria-labelledby="home-heading">
        <span className="badge-student-email">Kenyan Campus Marketplace</span>
        <h1 id="home-heading" className="hero-title">
          Leaving campus? Clear your hostel. Just joined? Kit out your room.
        </h1>
        <p className="hero-lead">
          Buy, swap, and pass on textbooks, electronics, furniture, and hostel essentials with
          students at your own institution.
        </p>
        <div className="hero-actions">
          <Link to="/browse" className="btn btn-primary">
            Browse campus listings
          </Link>
          {isAuthenticated ? (
            <Link to="/listings/new" className="btn btn-accent">
              Post a listing
            </Link>
          ) : (
            <Link to="/register" className="btn btn-accent">
              Create student account
            </Link>
          )}
        </div>
      </section>

      <section className="lifecycle-section" aria-labelledby="lifecycle-heading">
        <h2 id="lifecycle-heading" className="section-heading">
          Shop by campus stage
        </h2>
        <div className="lifecycle-grid">
          <article className="lifecycle-card">
            <h3>Fresher Starter</h3>
            <p>
              Mattresses, study lamps, kettles, and first-year textbooks from seniors on your
              campus.
            </p>
            <Link to="/fresher-starter" className="lifecycle-link">
              Explore Fresher Starter
            </Link>
          </article>

          <article className="lifecycle-card">
            <h3>Mid-Stay Swaps</h3>
            <p>
              Trade calculators, lab coats, routers, and furniture as your courses and hostels
              change.
            </p>
            <Link to="/browse" className="lifecycle-link">
              Browse all swaps &amp; sales
            </Link>
          </article>

          <article className="lifecycle-card">
            <h3>Leavers&apos; Clearance</h3>
            <p>
              Graduating or moving out? List items with your move-out date so incoming students
              pick them up before you leave.
            </p>
            <Link to="/leavers-clearance" className="lifecycle-link">
              View Leavers&apos; Clearance
            </Link>
          </article>
        </div>
      </section>
    </div>
  );
}
