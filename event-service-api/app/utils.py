from datetime import date
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError


def get_quarter_dates(input_date: date):
    # Define quarter start months
    quarters = [1, 4, 7, 10]

    year = input_date.year
    month = input_date.month

    # Find current quarter
    for q in quarters:
        if month >= q:
            current_q = q
    current_start = date(year, current_q, 1)

    # Find next quarter
    idx = quarters.index(current_q)
    if idx == len(quarters) - 1:  # if last quarter, roll to next year
        next_start = date(year + 1, 1, 1)
    else:
        next_start = date(year, quarters[idx + 1], 1)

    return current_start, next_start



def precreate_partitions(db: Session) -> None:
    """
    Pre-create database partitions for future month.

    Args:
        db (Session): SQLAlchemy session.
        months_ahead (int): How many quarters ahead to create partitions for.
                            Default = 2 (i.e., next 2 quarters).

    Raises:
        SQLAlchemyError: If database execution fails.
    """
    try:
        current_month,next_month = get_quarter_dates(date.today())
           
        db.execute(
            text("SELECT create_sim_events_partition(:start_date)"),
            {"start_date": current_month},
        )

        db.execute(
            text("SELECT create_sim_events_partition(:start_date)"),
            {"start_date": next_month},
        )
        
        db.commit()
    except SQLAlchemyError as e:
        db.rollback()
        raise e


