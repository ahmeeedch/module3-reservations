#include <stdio.h>
#include <string.h>
#include <ctype.h>
#include <time.h>

#include "../src/WC_reservation.h"

static int WC_egal(const char *a, const char *b)
{
    while (*a && *b) {
        if (tolower((unsigned char)*a++) != tolower((unsigned char)*b++))
            return 0;
    }
    return *a == *b;
}

static WC_Reservation g_res[MAX_RESERVATIONS];
static size_t g_nres = 0;
static WC_Vol g_vols[MAX_VOLS];

static void WC_charger(void)
{
    if (!WC_chargerReservations(CHEMIN_RESERVATIONS, g_res,
                             MAX_RESERVATIONS, &g_nres))
        g_nres = 0;
}

int main(int argc, char *argv[])
{
    size_t nv = WC_listerVols(g_vols, MAX_VOLS);
    size_t i;
    time_t maintenant = time(NULL);
    char buf[200];

    WC_charger();

    if (argc >= 3 && strcmp(argv[1], "ville") == 0) {
        int r = WC_ia_corriger_ville(argv[2], buf, sizeof(buf));
        if (r == 1)
            printf("Ville valide : %s\n", buf);
        else if (r == 2)
            printf("Vouliez-vous dire : %s ?\n", buf);
        else
            printf("Ville inconnue.\n");
    } else if (argc >= 2 && strcmp(argv[1], "prix") == 0) {
        for (i = 0; i < nv; i++) {
            int nb = WC_ia_compter_reservations(g_res, g_nres, g_vols[i].id);
            double p = WC_ia_prix_dynamique(&g_vols[i], nb, maintenant,
                                         buf, sizeof(buf));
            printf("Vol %d %s->%s base %.2f -> %.2f DT (%s)\n",
                   g_vols[i].id, g_vols[i].villeDepart,
                   g_vols[i].villeArrivee, g_vols[i].prixBase, p, buf);
        }
    } else if (argc >= 4 && strcmp(argv[1], "recommander") == 0) {
        WC_Vol cand[MAX_VOLS];
        double prix[MAX_VOLS];
        size_t nc = 0;
        int best;

        for (i = 0; i < nv; i++) {
            if (WC_egal(g_vols[i].villeDepart, argv[2]) &&
                WC_egal(g_vols[i].villeArrivee, argv[3])) {
                int nb = WC_ia_compter_reservations(g_res, g_nres,
                                                 g_vols[i].id);
                cand[nc] = g_vols[i];
                prix[nc] = WC_ia_prix_dynamique(&cand[nc], nb, maintenant,
                                             NULL, 0);
                printf("Vol %d : %.2f DT, %d min, %d escale(s), "
                       "score %.1f\n", cand[nc].id, prix[nc],
                       WC_dureeVolMinutes(&cand[nc]), cand[nc].escales,
                       WC_ia_score_vol(&cand[nc], prix[nc]));
                nc++;
            }
        }
        best = WC_ia_meilleur_vol(cand, prix, nc);
        if (best < 0)
            printf("Aucun vol %s -> %s.\n", argv[2], argv[3]);
        else
            printf("RECOMMANDE : vol %d\n", cand[best].id);
    } else if (argc >= 2 && strcmp(argv[1], "anomalies") == 0) {
        int trouve = 0;

        for (i = 0; i < g_nres; i++) {
            if (WC_ia_anomalie(g_res, g_nres, i, buf, sizeof(buf))) {
                printf("Reservation %d : %s\n", g_res[i].id, buf);
                trouve = 1;
            }
        }
        if (!trouve)
            printf("Aucune anomalie sur %lu reservation(s).\n",
                   (unsigned long)g_nres);
    } else {
        printf("Usage : ./test_ia ville X | prix | "
               "recommander Depart Arrivee | anomalies\n");
    }
    return 0;
}
