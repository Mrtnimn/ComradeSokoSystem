import ListingsCatalogView from '../components/ListingsCatalogView';

export default function FresherStarterPage() {
  return (
    <ListingsCatalogView
      title="Fresher Starter"
      subtitle="Hostel mattresses, study lamps, kettles, and first-year textbooks from seniors on your campus."
      fixedLifecycleStage="fresher_essentials"
      showLifecycleFilter={false}
    />
  );
}
