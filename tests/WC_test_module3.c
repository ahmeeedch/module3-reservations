/*
 * test_module3.c — tests automatiques du module Reservations (make test).
 * Chaque test affiche OK ou ECHEC ; le programme renvoie le nombre d'echecs (0 = tout va bien).
 * Les tests travaillent dans un dossier temporaire (CA_DONNEES) : les vrais fichiers data/ ne sont jamais touches.
 */
#define _DEFAULT_SOURCE 1
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "../src/WC_reservation.h"

/* regle de prix officielle de reservation.c (on la teste telle quelle, sans la modifier) */
double WC_calculerPrixReservation(double prixBase, const char *classe, int repas, int pmr, int bagageSup);

static int echecs = 0, total = 0;
static char dossier[256];

static void WC_verifier(int condition, const char *nom)
{
    total++;
    if (condition) printf("  OK      %s\n", nom);
    else { printf("  ECHEC   %s\n", nom); echecs++; }
}

static void WC_ecrire_fichier(const char *nom, const char *contenu)
{
    char ch[512];
    FILE *f;
    snprintf(ch, sizeof ch, "%s/%s", dossier, nom);
    f = fopen(ch, "w");
    if (f) { fputs(contenu, f); fclose(f); }
}

static int nb_rappels;
static char derniere_action[32];
static void WC_rappel(const char *action, int id, const char *details, void *d)
{
    (void) id; (void) details; (void) d;
    nb_rappels++;
    snprintf(derniere_action, sizeof derniere_action, "%s", action);
}

static void WC_test_regle_prix(void)
{
    printf("Regle de prix officielle (WC_reservation.c)\n");
    WC_verifier(fabs(WC_calculerPrixReservation(450, "Economique", 0, 0, 0) - 450.0) < 1e-6, "economique sans option = prix de base");
    WC_verifier(fabs(WC_calculerPrixReservation(450, "Economique", 1, 1, 4) - 595.0) < 1e-6, "450 + repas 25 + 4 bagages x 30 = 595");
    WC_verifier(fabs(WC_calculerPrixReservation(400, "Affaires", 0, 0, 0) - 720.0) < 1e-6, "affaires = x1,8");
    WC_verifier(fabs(WC_calculerPrixReservation(400, "Premiere", 0, 1, 0) - 1080.0) < 1e-6, "premiere = x2,7, PMR gratuit");
    WC_verifier(WC_calculerPrixReservation(400, "Inconnue", 0, 0, 0) < 0, "classe inconnue refusee");
    WC_verifier(WC_calculerPrixReservation(-5, "Economique", 0, 0, 0) < 0, "prix negatif refuse");
    WC_verifier(WC_calculerPrixReservation(400, "Economique", 2, 0, 0) < 0, "repas different de 0/1 refuse");
}

static void WC_test_lecture(void)
{
    WC_MpVol *v = NULL; WC_MpResa *r = NULL; WC_MpPassager *p = NULL;
    int nv, nr, np;
    printf("Lecture des fichiers\n");
    nv = WC_mp_lire_vols(&v); nr = WC_mp_lire_resas(&r); np = WC_mp_lire_passagers(&p);
    WC_verifier(nv == 3, "3 vols lus (ligne invalide ignoree)");
    WC_verifier(nr == 4, "4 reservations lues");
    WC_verifier(np == 2, "2 passagers lus");
    WC_verifier(WC_mp_vol(v, nv, 2001) && strcmp(WC_mp_vol(v, nv, 2001)->arrivee, "Paris") == 0, "vol 2001 va a Paris");
    WC_verifier(WC_mp_resa(r, nr, 3) && strcmp(WC_mp_resa(r, nr, 3)->siege, "12A") == 0, "reservation 3 : siege 12A");
    WC_verifier(WC_mp_passager(p, np, 1002) && strcmp(WC_mp_passager(p, np, 1002)->prenom, "Sarra") == 0, "passager 1002 = Sarra");
    WC_verifier(WC_mp_confirmees(r, nr, 2001) == 2, "2 reservations non annulees sur le vol 2001");
    WC_verifier(WC_mp_siege_occupe(r, nr, 2001, "12a", 0) == 3, "siege 12A occupe (majuscules/minuscules ignorees)");
    WC_verifier(WC_mp_siege_occupe(r, nr, 2001, "15C", 0) == 0, "siege d'une reservation annulee = libre");
    WC_verifier(WC_mp_siege_occupe(r, nr, 2001, "12A", 3) == 0, "on peut ignorer sa propre reservation");
    WC_verifier(WC_mp_capacite(2001) == 2 && WC_mp_capacite(2003) == 120, "capacites.txt lu, 120 par defaut");
    free(v); free(r); free(p);
}

static void WC_test_dates_et_prix(void)
{
    time_t t0 = WC_mp_temps("2026-11-10 08:00");
    printf("Dates et prix conseille\n");
    WC_verifier(WC_mp_temps("pas une date") == (time_t) -1, "date illisible detectee");
    WC_verifier(fabs(WC_mp_jours_avant("2026-11-15 08:00", t0) - 5.0) < 0.05, "5 jours entre le 10 et le 15");
    WC_verifier(WC_mp_prix_conseille(450, 0.5, 30) == 450, "demande normale, 30 jours : prix inchange");
    WC_verifier(WC_mp_prix_conseille(450, 0.95, 2) > 450, "vol presque plein et proche : prix conseille plus haut");
    WC_verifier(WC_mp_prix_conseille(450, 0.1, 90) < 450, "vol vide et lointain : prix conseille plus bas");
    WC_verifier(WC_mp_prix_conseille(450, 1.0, 0.5) <= 450 * 1.40 && WC_mp_prix_conseille(450, 0.0, 200) >= 450 * 0.85, "jamais plus de +40 % ni moins de -15 %");
    WC_verifier(fmod(WC_mp_prix_conseille(437, 0.7, 10), 5.0) == 0.0, "arrondi a 5 DT");
    WC_verifier(WC_mp_prix_conseille(450, 0.9, -1) == 450, "vol deja parti : pas de conseil");
    WC_verifier(strcmp(WC_mp_classe_rangee(2), "Premiere") == 0 && strcmp(WC_mp_classe_rangee(5), "Affaires") == 0 &&
             strcmp(WC_mp_classe_rangee(20), "Economique") == 0, "classe selon la rangee du plan de cabine");
}

static void WC_test_surreservation(void)
{
    double zero[100], vingt[100], risque = 1.0;
    int i, k;
    printf("Surreservation\n");
    for (i = 0; i < 100; i++) { zero[i] = 0.0; vingt[i] = 0.2; }
    WC_verifier(WC_mp_surreservation(zero, 100, 100, 0.05, &risque) == 0, "personne n'annule : aucune surreservation");
    k = WC_mp_surreservation(vingt, 100, 100, 0.05, &risque);
    WC_verifier(k >= 10 && k <= 25, "20 % d'annulations sur 100 places : entre 10 et 25 billets en plus");
    WC_verifier(risque <= 0.05, "risque de debordement <= 5 %");
    WC_verifier(WC_mp_surreservation(vingt, 100, 100, 0.01, NULL) < k, "risque plus faible accepte -> moins de billets en plus");
    WC_verifier(WC_mp_surreservation(NULL, 0, 120, 0.05, NULL) > 0, "vol sans reservation : risque moyen par defaut (20 %)");
}

static void WC_test_audit(void)
{
    WC_MpResa a[3], b[3];
    printf("Journal d'audit\n");
    memset(a, 0, sizeof a); memset(b, 0, sizeof b);
    a[0].id = 1; strcpy(a[0].siege, "12A"); strcpy(a[0].statut, "CONFIRMEE"); a[0].prix = 450;
    a[1].id = 2; strcpy(a[1].siege, "14C"); strcpy(a[1].statut, "CONFIRMEE"); a[1].prix = 450;
    b[0] = a[0]; b[1] = a[1];
    nb_rappels = 0;
    WC_verifier(WC_mp_audit_comparer(a, 2, b, 2, WC_rappel, NULL) == 0 && nb_rappels == 0, "fichiers identiques : rien a signaler");
    strcpy(b[0].siege, "20B");
    WC_verifier(WC_mp_audit_comparer(a, 2, b, 2, WC_rappel, NULL) == 1 && strcmp(derniere_action, "MODIFICATION") == 0, "changement de siege = MODIFICATION");
    strcpy(b[0].siege, "12A"); strcpy(b[1].statut, "ANNULEE");
    WC_mp_audit_comparer(a, 2, b, 2, WC_rappel, NULL);
    WC_verifier(strcmp(derniere_action, "ANNULATION") == 0, "statut -> ANNULEE = ANNULATION");
    b[1] = a[1]; b[2] = a[1]; b[2].id = 7;
    WC_mp_audit_comparer(a, 2, b, 3, WC_rappel, NULL);
    WC_verifier(strcmp(derniere_action, "AJOUT") == 0, "nouvelle ligne = AJOUT");
    nb_rappels = 0;
    WC_mp_audit_comparer(a, 2, b, 1, WC_rappel, NULL);
    WC_verifier(nb_rappels == 1 && strcmp(derniere_action, "SUPPRESSION") == 0, "ligne disparue = SUPPRESSION");
}

static void WC_test_attente_alertes(void)
{
    WC_MpAlerte *al = NULL;
    int n;
    printf("Liste d'attente et alertes de prix\n");
    WC_verifier(WC_mp_attente_ajouter(1001, 2001) == 1, "inscription du passager 1001");
    WC_verifier(WC_mp_attente_ajouter(1001, 2001) == 0, "pas de double inscription");
    WC_verifier(WC_mp_attente_ajouter(1002, 2001) == 1, "inscription du passager 1002");
    WC_verifier(WC_mp_attente_position(1002, 2001) == 2, "1002 est 2e");
    WC_verifier(WC_mp_attente_proposer(2001) == 1001, "place liberee proposee au premier inscrit");
    WC_verifier(WC_mp_attente_proposer(2001) == 1002, "place suivante proposee au second");
    WC_verifier(WC_mp_attente_proposer(2001) == 0, "plus personne en attente");
    WC_verifier(WC_mp_attente_changer(1001, 2001, "SERVI") == 1 && WC_mp_attente_position(1002, 2001) == 1, "apres SERVI, 1002 devient 1er");
    WC_verifier(WC_mp_alerte_ajouter(1001, 2003, 320) == 1 && WC_mp_alerte_ajouter(1001, 2003, 320) == 0, "alerte de prix ajoutee une seule fois");
    n = WC_mp_alertes_lire(&al);
    WC_verifier(n == 1 && al[0].prix_initial == 320, "alerte relue avec son prix de depart");
    free(al);
    WC_verifier(WC_mp_alerte_retirer(1001, 2003) == 1 && WC_mp_alertes_lire(&al) == 0, "alerte retiree");
    free(al);
}

static void WC_test_calendrier(void)
{
    WC_MpVol *v = NULL;
    int n = WC_mp_lire_vols(&v);
    printf("Calendrier des prix\n");
    WC_verifier(WC_mp_prix_min_jour(v, n, "", "", 2026, 11, 15) == 320, "le 15/11 : vol le moins cher a 320 DT");
    WC_verifier(WC_mp_prix_min_jour(v, n, "tunis", "paris", 2026, 11, 15) == 450, "filtre villes sans tenir compte des majuscules");
    WC_verifier(WC_mp_prix_min_jour(v, n, "", "", 2026, 11, 16) < 0, "aucun vol le 16/11");
    free(v);
}

int main(void)
{
    char modele[] = "/tmp/test_module3_XXXXXX";
    if (mkdtemp(modele) == NULL) { perror("mkdtemp"); return 1; }
    snprintf(dossier, sizeof dossier, "%s", modele);
    setenv("CA_DONNEES", dossier, 1);
    WC_ecrire_fichier("vols.txt", "2001;Tunis;Paris;2026-11-15 08:00;2026-11-15 11:00;450;0\n"
                               "2003;Tunis;Rome;2026-11-15 09:00;2026-11-15 11:00;320;0\n"
                               "ligne;invalide\n"
                               "2101;Tunis;Dubai;2026-12-05 06:00;2026-12-05 15:00;1100;1\n");
    WC_ecrire_fichier("reservations.txt", "1;1001;2001;Economique;15C;1;1;4;595.00;ANNULEE;2026-10-18 01:08\n"
                                       "3;1002;2001;Economique;12A;0;0;0;450.00;CONFIRMEE;2026-10-19 10:05\n"
                                       "4;1002;2003;Economique;20B;0;0;0;320.00;CONFIRMEE;2026-10-19 10:10\n"
                                       "5;1001;2001;Affaires;5A;1;0;0;835.00;CONFIRMEE;2026-10-20 09:00\n");
    WC_ecrire_fichier("passagers.txt", "1001;Ben Ali;Ahmed;ahmed@example.com\n1002;Trabelsi;Sarra;sarra@example.com\n");
    WC_ecrire_fichier("capacites.txt", "2001;2\n");

    WC_test_regle_prix();
    WC_test_lecture();
    WC_test_dates_et_prix();
    WC_test_surreservation();
    WC_test_audit();
    WC_test_attente_alertes();
    WC_test_calendrier();
    printf("\n%d tests, %d echec(s)\n", total, echecs);
    return echecs;
}
