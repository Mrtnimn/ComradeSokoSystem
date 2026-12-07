import ListingsCatalogView from '../components/ListingsCatalogView';

export default function LeaversClearancePage() {
  return (
    <ListingsCatalogView
      title="Leavers' Clearance"
      subtitle="Graduating or moving out? Grab hostel furniture, appliances, and books before move-out day."
      fixedLifecycleStage="leaving_clearance"
      showLifecycleFilter={false}
      showAvailableBefore
      defaultOrdering="available_until"
    />
  );
}
