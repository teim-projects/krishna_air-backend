
def profile_clusters(
    customer_features,
    labels,
    feature_names,
):
    """
    Create customer-level cluster profiles.
    """

    if len(customer_features) != len(labels):
        raise ValueError(
            "Customer features and cluster labels "
            "must have the same length."
        )

    clusters = {}

    for customer, label in zip(customer_features, labels):
        cluster = int(label)

        if cluster not in clusters:
            clusters[cluster] = []

        clusters[cluster].append(customer)

    profiles = []

    for cluster in sorted(clusters):
        cluster_customers = clusters[cluster]

        profile = {
            "cluster": cluster,
            "customer_count": len(cluster_customers),
        }

        for feature in feature_names:
            values = [
                float(customer.get(feature, 0) or 0)
                for customer in cluster_customers
            ]

            average = sum(values) / len(values)

            profile[f"avg_{feature}"] = round(average, 2)

        revenue = profile.get("avg_revenue", 0)
        transactions = profile.get("avg_transaction_count", 0)
        followups = profile.get("avg_followup_count", 0)
        leads = profile.get("avg_lead_count", 0)

        if revenue > 0 or transactions > 0:
            profile["cluster_name"] = "Revenue-Generating Customers"
        elif followups >= 1.5:
            profile["cluster_name"] = "Follow-up-Engaged Prospects"
        elif leads == 0 and followups == 0:
            profile["cluster_name"] = "Unengaged Customers"
        elif leads >= 1.5:
            profile["cluster_name"] = "Lead-Engaged Customers"
        elif leads > 0:
            profile["cluster_name"] = "Low Lead-Activity Customers"
        else:
            profile["cluster_name"] = "Low-Activity Customers"

        profiles.append(profile)

    return profiles
