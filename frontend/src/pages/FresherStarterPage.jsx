import ListingsCatalogView from '../components/ListingsCatalogView';

export default function FresherStarterPage() {
  return (
    <ListingsCatalogView
      title="Fresher Starter"
      subtitle="Everything you need for day one on campus—mattresses, kettles, lamps, and first-year books."
      fixedLifecycleStage="fresher_essentials"
      showLifecycleFilter={false}
    />
  );
}
