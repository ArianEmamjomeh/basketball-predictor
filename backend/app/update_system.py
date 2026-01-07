"""
Main update system that orchestrates all updates:
1. Updates game results from NBA API
2. Validates predictions against actual results
3. Updates team statistics
4. Optionally retrains the model
"""

from datetime import datetime
from app.models import SessionLocal
from app.update_results import update_game_results
from app.ml_model import validate_predictions
from app.collect_data import collect_team_stats
from app.nba_api import NBAApiClient
from app.train_model import main as train_model


def update_all(retrain_model: bool = False):
    """
    Run all update processes
    
    Args:
        retrain_model: If True, retrain the model after updating data
    """
    print("=" * 60)
    print("NBA Predictor - Full System Update")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    db = SessionLocal()
    api_client = NBAApiClient()

    try:
        # Step 1: Update game results
        print("\n[1/4] Updating game results...")
        print("-" * 60)
        result_update = update_game_results(days_back=7)
        
        if result_update:
            print(f"✓ Updated {result_update['completed']} completed games")
            print(f"✓ Updated scores for {result_update['updated']} games")

        # Step 2: Validate predictions
        print("\n[2/4] Validating predictions...")
        print("-" * 60)
        accuracy = validate_predictions(db)
        if accuracy is not None:
            print(f"✓ Validation complete: {accuracy:.2%} accuracy")

        # Step 3: Update team statistics
        print("\n[3/4] Updating team statistics...")
        print("-" * 60)
        season = api_client.get_current_season()
        collect_team_stats(db, api_client, [season])
        print("✓ Team statistics updated")

        # Step 4: Retrain model (optional)
        if retrain_model:
            print("\n[4/4] Retraining model...")
            print("-" * 60)
            train_model()
            print("✓ Model retrained")
        else:
            print("\n[4/4] Skipping model retraining")
            print("  (Set retrain_model=True to retrain)")

        print("\n" + "=" * 60)
        print("Update complete!")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Error during update: {e}")
        import traceback
        traceback.print_exc()

    finally:
        db.close()


def quick_update():
    """Quick update: just update results and validate predictions"""
    print("=" * 60)
    print("NBA Predictor - Quick Update")
    print("=" * 60)

    db = SessionLocal()

    try:
        # Update game results
        print("\n[1/2] Updating game results...")
        result_update = update_game_results(days_back=3)
        
        # Validate predictions
        print("\n[2/2] Validating predictions...")
        validate_predictions(db)

        print("\n✓ Quick update complete!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        db.close()


if __name__ == "__main__":
    import sys
    
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--retrain":
        update_all(retrain_model=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "--quick":
        quick_update()
    else:
        # Default: full update without retraining
        update_all(retrain_model=False)

