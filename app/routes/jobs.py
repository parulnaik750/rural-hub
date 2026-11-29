from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import JobListing, JobApplication, WorkerProfile
from app import db
from app.services_helper import award_reward_points, create_notification

jobs = Blueprint('jobs', __name__)

@jobs.route('/')
def index():
    category = request.args.get('category')
    location = request.args.get('location')
    
    query = JobListing.query.filter_by(status='open')
    if category:
        query = query.filter(JobListing.category.ilike(f'%{category}%'))
    if location:
        query = query.filter(JobListing.location.ilike(f'%{location}%'))
        
    job_list = query.order_by(JobListing.created_at.desc()).all()
    workers = WorkerProfile.query.filter_by(is_available=True).limit(6).all()
    return render_template('jobs/index.html', jobs=job_list, workers=workers)

@jobs.route('/<int:job_id>')
def details(job_id):
    job = JobListing.query.get_or_404(job_id)
    return render_template('jobs/details.html', job=job)

@jobs.route('/post', methods=['GET', 'POST'])
@login_required
def post_job():
    if request.method == 'POST':
        title = request.form.get('title')
        category = request.form.get('category')
        description = request.form.get('description')
        wage = request.form.get('wage')
        wage_type = request.form.get('wage_type', 'day')
        location = request.form.get('location')
        contact_phone = request.form.get('contact_phone') or current_user.mobile
        
        if not all([title, category, description, wage, location]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('jobs.post_job'))
            
        new_job = JobListing(
            employer_id=current_user.id,
            title=title,
            category=category,
            description=description,
            wage=float(wage),
            wage_type=wage_type,
            location=location,
            contact_phone=contact_phone
        )
        db.session.add(new_job)
        db.session.commit()
        
        flash('Work opportunity posted successfully!', 'success')
        return redirect(url_for('jobs.details', job_id=new_job.id))
        
    return render_template('jobs/post.html')

@jobs.route('/<int:job_id>/apply', methods=['POST'])
@login_required
def apply(job_id):
    job = JobListing.query.get_or_404(job_id)
    if job.employer_id == current_user.id:
        flash('You cannot apply to your own job listing.', 'danger')
        return redirect(url_for('jobs.details', job_id=job_id))
        
    existing = JobApplication.query.filter_by(job_id=job.id, worker_id=current_user.id).first()
    if existing:
        flash('You have already applied for this position.', 'info')
        return redirect(url_for('jobs.details', job_id=job_id))
        
    message = request.form.get('message', 'I am interested in this work.')
    application = JobApplication(
        job_id=job.id,
        worker_id=current_user.id,
        message=message
    )
    db.session.add(application)
    
    create_notification(
        job.employer_id,
        'New Job Applicant',
        f'{current_user.name} applied for your job "{job.title}".',
        url_for('dashboards.index')
    )
    db.session.commit()
    
    flash('Application submitted successfully! The employer will contact you.', 'success')
    return redirect(url_for('jobs.details', job_id=job_id))

@jobs.route('/worker-profile', methods=['GET', 'POST'])
@login_required
def worker_profile():
    profile = WorkerProfile.query.filter_by(user_id=current_user.id).first()
    if request.method == 'POST':
        skill_category = request.form.get('skill_category')
        experience_years = int(request.form.get('experience_years', 1))
        daily_wage = float(request.form.get('daily_wage', 400.0))
        location = request.form.get('location')
        bio = request.form.get('bio')
        
        if not profile:
            profile = WorkerProfile(user_id=current_user.id)
            db.session.add(profile)
            award_reward_points(current_user.id, 25, 'profile_created', 'Created verified local worker profile')
            
        profile.skill_category = skill_category
        profile.experience_years = experience_years
        profile.daily_wage = daily_wage
        profile.location = location
        profile.bio = bio
        db.session.commit()
        
        flash('Your worker profile was updated successfully!', 'success')
        return redirect(url_for('jobs.index'))
        
    return render_template('jobs/worker_profile.html', profile=profile)
