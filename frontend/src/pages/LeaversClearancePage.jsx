import ListingsCatalogView from '../components/ListingsCatalogView';

export default function LeaversClearancePage() {
  return (
    <ListingsCatalogView
      title="Leavers' Clearance"
      subtitle="Items from students moving out or graduating—grab good deals before their move-out date."
      fixedLifecycleStage="leaving_clearance"
      showLifecycleFilter={false}
      showAvailableBefore
      defaultOrdering="available_until"
    />
  );
}
